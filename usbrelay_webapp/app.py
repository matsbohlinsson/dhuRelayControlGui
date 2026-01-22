#!/usr/bin/env python3
import os
import re
import subprocess
from typing import Dict, Tuple

from flask import Flask, jsonify, render_template, request

APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8080"))

# Prefix/ID used by usbrelay tool. Example: "6QMBS" so relay 1 is "6QMBS_1"
USBRELAY_PREFIX = os.getenv("USBRELAY_PREFIX", "6QMBS")

# Total relays on your board
RELAY_COUNT = int(os.getenv("RELAY_COUNT", "8"))

# Camera URL to embed (iframe)
CAMERA_URL = os.getenv("CAMERA_URL", "http://10.243.1.5:8889/cam/")

# Friendly names for relays (1-indexed)
RELAY_NAMES = {
    1: "KeyOn",
    2: "Main Power",
    3: "DU Power",
    # 4..8 default below
}

# 4 predefined actions. For now: touch files so you see it works.
ACTIONS = [
    ("Action 1", "touch /tmp/usbrelay_action1"),
    ("Action 2", "touch /tmp/usbrelay_action2"),
    ("Action 3", "touch /tmp/usbrelay_action3"),
    ("Action 4", "touch /tmp/usbrelay_action4"),
]

# If you don't want to enter sudo password:
# - Run the app as root (sudo python3 app.py), OR
# - Add sudoers rule to allow passwordless usbrelay for your user.
USE_SUDO = os.getenv("USBRELAY_USE_SUDO", "1") == "1"

app = Flask(__name__)

_state_cache: Dict[int, int] = {i: 0 for i in range(1, RELAY_COUNT + 1)}


def relay_label(idx: int) -> str:
    return RELAY_NAMES.get(idx, f"Relay {idx}")


def _run(cmd: str) -> Tuple[int, str, str]:
    '''Run a shell command. Returns (rc, stdout, stderr).'''
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def usbrelay_cmd(args: str) -> str:
    # Force full path if you want (e.g. /usr/local/bin/usbrelay)
    base = f"usbrelay {args}".strip()
    if USE_SUDO:
        return f"sudo {base}"
    return base


def read_usbrelay_states() -> Dict[int, int]:
    '''
    Try to read current relay states by running `usbrelay` with no args.
Most builds print lines like:
  6QMBS_1=0
  6QMBS_2=1
If parsing fails, we return the last known cache.
'''
    rc, out, err = _run(usbrelay_cmd(""))
    if rc != 0:
        return dict(_state_cache)

    states = {}
    pattern = re.compile(rf"\b{re.escape(USBRELAY_PREFIX)}_(\d+)\s*=\s*([01])\b")
    for line in out.splitlines():
        m = pattern.search(line)
        if m:
            idx = int(m.group(1))
            val = int(m.group(2))
            if 1 <= idx <= RELAY_COUNT:
                states[idx] = val

    if not states:
        return dict(_state_cache)

    _state_cache.update(states)
    return dict(_state_cache)


def set_relay(idx: int, value: int) -> None:
    if idx < 1 or idx > RELAY_COUNT:
        raise ValueError("invalid relay index")
    if value not in (0, 1):
        raise ValueError("invalid relay value")

    rc, out, err = _run(usbrelay_cmd(f"{USBRELAY_PREFIX}_{idx}={value}"))
    if rc != 0:
        raise RuntimeError(err or out or f"usbrelay failed with rc={rc}")

    _state_cache[idx] = value


def run_action(action_idx: int) -> None:
    if action_idx < 0 or action_idx >= len(ACTIONS):
        raise ValueError("invalid action index")
    cmd = ACTIONS[action_idx][1]
    rc, out, err = _run(cmd)
    if rc != 0:
        raise RuntimeError(err or out or f"action failed with rc={rc}")


@app.get("/")
def index():
    relays = [{"id": i, "name": relay_label(i)} for i in range(1, RELAY_COUNT + 1)]
    actions = [{"id": i, "name": ACTIONS[i][0]} for i in range(len(ACTIONS))]
    return render_template("index.html", relays=relays, actions=actions, camera_url=CAMERA_URL)


@app.get("/api/relays")
def api_relays_get():
    return jsonify(read_usbrelay_states())


@app.post("/api/relays/<int:idx>")
def api_relays_set(idx: int):
    data = request.get_json(force=True, silent=True) or {}
    value = int(data.get("value", -1))
    try:
        set_relay(idx, value)
        return jsonify({"ok": True, "id": idx, "value": value})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.post("/api/actions/<int:action_idx>")
def api_action_run(action_idx: int):
    try:
        run_action(action_idx)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.get("/api/health")
def api_health():
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host=APP_HOST, port=APP_PORT, debug=False)
