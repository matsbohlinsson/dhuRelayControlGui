# usbrelay_webapp (RPi)

A small web app to toggle 8 relays via the `usbrelay` CLI tool, plus 4 predefined actions.

## 1) Install dependencies (recommended: virtualenv)
Raspberry Pi OS / Debian may block system-wide pip installs (PEP 668). Use a venv:

```bash
sudo apt update
sudo apt install -y python3-venv python3-full

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 2) Running (LAN)
The app binds to `0.0.0.0` by default, so it is reachable on your local network.

```bash
sudo -E .venv/bin/python app.py
```

Open in browser:
- `http://<rpi-ip>:8080/`

## 3) Sudo for usbrelay
The app runs `sudo usbrelay ...`. Options:

### Option A: Run the app as root
```bash
sudo -E .venv/bin/python app.py
```

### Option B: Sudoers (recommended)
Allow your user to run usbrelay without password.

```bash
which usbrelay
# e.g. /usr/local/bin/usbrelay

sudo visudo
```

Add a rule like:
```
mats ALL=(ALL) NOPASSWD: /usr/local/bin/usbrelay
```

> You said not to worry about security; this is purely for convenience on a trusted LAN.

## 4) Configuration (optional)
Environment variables:
- `USBRELAY_PREFIX` (default `6QMBS`)
- `RELAY_COUNT` (default `8`)
- `CAMERA_URL` (default `http://10.243.1.5:8889/cam/`)
- `APP_HOST` (default `0.0.0.0`)
- `APP_PORT` (default `8080`)
- `USBRELAY_USE_SUDO` (default `1`)

Example:
```bash
export USBRELAY_PREFIX=6QMBS
export CAMERA_URL=http://10.243.1.5:8889/cam/
export APP_PORT=8080
sudo -E .venv/bin/python app.py
```

## 5) Actions
Edit the `ACTIONS` list in `app.py` to run whatever commands you want.

Right now they do:
- `touch /tmp/usbrelay_action1` ... `/tmp/usbrelay_action4`

## 6) Systemd (optional)
```bash
sudo mkdir -p /opt/usbrelay_webapp
sudo rsync -a --delete ./ /opt/usbrelay_webapp/
sudo cp systemd/usbrelay-web.service /etc/systemd/system/usbrelay-web.service
sudo systemctl daemon-reload
sudo systemctl enable --now usbrelay-web.service
sudo systemctl status usbrelay-web.service
```

## Notes
If relay status does not update, your `usbrelay` binary may print a different output format.
Toggles will still work (the app keeps a small cache), but you may need to adjust parsing in `read_usbrelay_states()`.
