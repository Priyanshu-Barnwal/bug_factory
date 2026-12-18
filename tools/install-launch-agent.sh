#!/usr/bin/env bash
# Run the Bug Factory web UI as a macOS launch agent: it starts at login, restarts if it stops, and so the
# nightly run (Settings → Nightly run) can work your bugs overnight.
#
#   tools/install-launch-agent.sh            install (or reinstall) and start it
#   tools/install-launch-agent.sh --remove   stop it and remove it
#
# Stop a web UI you started yourself (./run-ui.sh) first: both use port 8765.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="local.pvs-bug-factory.webui"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
DOMAIN="gui/$(id -u)"

if [ "${1:-}" = "--remove" ]; then
  launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
  rm -f "$PLIST"
  echo "removed $LABEL"
  exit 0
fi

[ -x "$HERE/.venv/bin/python" ] || { echo "run python3 bugfactory.py setup first"; exit 1; }
launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
if lsof -nP -iTCP:8765 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "something is already serving port 8765 (a web UI you started?). Stop it, then run this again."; exit 1
fi

# The agent does not inherit your terminal: take the tool paths (claude, gh, node, Java/Gradle) and the
# corporate CA-bundle locations from your login shell. Credentials stay in the factory's .env.
"$HERE/.venv/bin/python" - "$HERE" "$PLIST" "$LABEL" <<'PY'
import os, plistlib, subprocess, sys
here, plist, label = sys.argv[1:4]
shell = os.environ.get("SHELL", "/bin/zsh")
env_out = subprocess.run([shell, "-lic", "env"], capture_output=True, text=True, timeout=60).stdout
login = dict(l.split("=", 1) for l in env_out.splitlines() if "=" in l and not l.startswith(" "))
keep = ["JAVA_HOME", "GRADLE_HOME", "GRAILS_HOME", "GROOVY_HOME", "SDKMAN_DIR", "SDKMAN_CANDIDATES_DIR", "LANG",
        "CORP_CA_BUNDLE", "CURL_CA_BUNDLE", "NODE_EXTRA_CA_CERTS", "PIP_CERT", "REQUESTS_CA_BUNDLE", "SSL_CERT_FILE"]
env = {k: login[k] for k in keep if login.get(k) and (k == "LANG" or os.path.exists(login[k]))}
path = [p for p in login.get("PATH", "").split(":") if p and "/T/" not in p and "claude-" not in p]
for need in [os.path.expanduser("~/.local/bin"), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]:
    if need not in path:
        path.append(need)
env["PATH"] = ":".join(path)
parent = os.path.dirname(here)
log = os.path.join(here, "logs", "webui_server.out")
os.makedirs(os.path.dirname(log), exist_ok=True)
os.makedirs(os.path.dirname(plist), exist_ok=True)
with open(plist, "wb") as f:
    plistlib.dump({"Label": label,
                   "ProgramArguments": [os.path.join(here, ".venv/bin/python"), "-m",
                                        os.path.basename(here) + ".webui.server"],
                   "WorkingDirectory": parent, "EnvironmentVariables": env,
                   "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 30, "ProcessType": "Standard",
                   "StandardOutPath": log, "StandardErrorPath": log}, f)
missing = [t for t in ("claude", "gh", "node", "git") if not any(os.path.exists(os.path.join(p, t)) for p in path)]
print("wrote", plist, "| env:", ", ".join(sorted(env)))
if missing:
    print("WARNING: not found on PATH:", ", ".join(missing))
PY
plutil -lint "$PLIST" >/dev/null
launchctl bootstrap "$DOMAIN" "$PLIST"
for i in $(seq 1 20); do
  c=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/ || true); [ "$c" = 200 ] && break; sleep 2
done
echo "web UI: http://127.0.0.1:8765 (HTTP ${c:-?})"
echo "restart: launchctl kickstart -k $DOMAIN/$LABEL    remove: $0 --remove"
