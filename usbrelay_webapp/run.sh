#!/usr/bin/env bash
set -euo pipefail
export APP_HOST="${APP_HOST:-0.0.0.0}"
export APP_PORT="${APP_PORT:-8080}"
export USBRELAY_PREFIX="${USBRELAY_PREFIX:-6QMBS}"
export RELAY_COUNT="${RELAY_COUNT:-8}"
export CAMERA_URL="${CAMERA_URL:-http://10.243.1.5:8889/cam/}"
export USBRELAY_USE_SUDO="${USBRELAY_USE_SUDO:-1}"

python3 app.py
