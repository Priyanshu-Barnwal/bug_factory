#!/usr/bin/env bash
# Start the Bug Factory web UI (macOS/Linux). Same as: python3 bugfactory.py ui
exec python3 "$(cd "$(dirname "$0")" && pwd)/bugfactory.py" ui "$@"
