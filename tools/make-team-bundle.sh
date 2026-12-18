#!/usr/bin/env bash
# =====================================================================
# Build a TEAM bundle of PVS Bug Factory: code + the owner's shared
# environment setup (envs.yml, SSH keys, Oracle TLS certs, non-personal
# .env settings) — WITHOUT anyone's Jira / GitHub / Claude identity.
#
#   ./make-team-bundle.sh          → ../pvs_bug_factory_team.zip
#
# The environment pack holds DB passwords and SSH private keys, so it is
# AES-256 encrypted (openssl, PBKDF2). Send the zip by any channel; send
# the passphrase by a DIFFERENT channel (e.g. a Teams DM, never the same
# email/thread as the zip). Recipients run bugfactory.py setup (setup.cmd on Windows).
# =====================================================================
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"   # this script lives in tools/
PKG="$(basename "$HERE")"
PARENT="$(dirname "$HERE")"
PVS_DIR="$HOME/.pvsignal"
ENVS_YML="${PVS_ENVS_YML:-$PVS_DIR/envs.yml}"
OUT="${1:-$PARENT/pvs_bug_factory_team.zip}"   # optional: output path

say(){ printf '\n\033[1m%s\033[0m\n' "$*"; }
ok(){  printf '  \033[32m✓\033[0m %s\n' "$*"; }
die(){ printf '  \033[31m✗\033[0m %s\n' "$*"; exit 1; }

PY="$HERE/.venv/bin/python"; [ -x "$PY" ] || die "run python3 bugfactory.py setup first (need .venv with pyyaml)"
[ -f "$ENVS_YML" ] || die "no envs.yml at $ENVS_YML"
command -v openssl >/dev/null || die "openssl not found"

STAGE="$(mktemp -d)"; chmod 700 "$STAGE"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/pack/keys" "$STAGE/pack/certs" "$STAGE/team"

# ---- 1. portable envs.yml + the key/cert files it references ----------
# key_path / tls_ca are absolute paths on THIS machine. Copy each referenced
# file into the pack and rewrite the path to a __PVS_DIR__ placeholder that
# bugfactory.py setup replaces with the recipient's own ~/.pvsignal.
say "1/3  Packing environments from $ENVS_YML"
"$PY" - "$ENVS_YML" "$STAGE/pack" <<'PY'
import os, shutil, sys, yaml
src, pack = sys.argv[1], sys.argv[2]
data = yaml.safe_load(open(src, encoding="utf-8")) or {}
copied = {}

def relocate(path, sub):
    p = os.path.expanduser(str(path).strip())
    if not os.path.isfile(p):
        sys.exit(f"  ✗ referenced file missing: {p}")
    name = os.path.basename(p)
    prev = copied.get((sub, name))
    if prev and os.path.realpath(prev) != os.path.realpath(p):
        sys.exit(f"  ✗ two different files share the name {name}; rename one")
    copied[(sub, name)] = p
    shutil.copy2(p, os.path.join(pack, sub, name))
    return f"__PVS_DIR__/{sub}/{name}"

envs = data.get("environments") or []
for env in envs:
    ssh = env.get("ssh") or {}
    if ssh.get("key_path"):
        ssh["key_path"] = relocate(ssh["key_path"], "keys")
    for s in (env.get("oracle_sources") or {}).values():
        if isinstance(s, dict) and s.get("tls_ca"):
            s["tls_ca"] = relocate(s["tls_ca"], "certs")
with open(os.path.join(pack, "envs.yml"), "w", encoding="utf-8") as f:
    yaml.safe_dump(data, f, sort_keys=False)
print(f"  ✓ {len(envs)} environments: " + ", ".join(e.get('name', '?') for e in envs))
print(f"  ✓ {sum(1 for k in copied if k[0]=='keys')} SSH key(s), "
      f"{sum(1 for k in copied if k[0]=='certs')} TLS cert(s)")
PY

# ---- 2. shared (non-personal) settings from the owner's .env ----------
# Drops identity + secrets + machine-specific paths; keeps tuning knobs
# (base branch, filter, confidence bar, timeouts, …).
say "2/3  Shared settings"
if [ -f "$HERE/.env" ]; then
  grep -E '^[A-Za-z_][A-Za-z0-9_]*=' "$HERE/.env" \
    | grep -vE '^[A-Za-z0-9_]*(TOKEN|PASSWORD|SECRET|KEY|EMAIL|_PATH|ENVS_YML|DRY_RUN)[A-Za-z0-9_]*=' \
    > "$STAGE/team/shared.env" || true
  ok "kept: $(cut -d= -f1 "$STAGE/team/shared.env" | tr '\n' ' ')"
else
  : > "$STAGE/team/shared.env"; ok "no .env — recipients get the defaults"
fi

# ---- skills the pipeline drives (Audit + fix uses diff-checker) --------
# They live in the owner's pvsignal clone under .claude/ (git-excluded there),
# so refresh the bundled copy from it — the owner's copy is the source of truth.
SIG="$(grep -E '^PVSIGNAL_PATH=' "$HERE/.env" 2>/dev/null | cut -d= -f2- || true)"; SIG="${SIG:-$HOME/projects/pvsignal}"
for sk in diff-checker; do
  if [ -f "$SIG/.claude/skills/$sk/SKILL.md" ]; then
    mkdir -p "$HERE/products/pvs/skills/$sk" && cp "$SIG/.claude/skills/$sk/SKILL.md" "$HERE/products/pvs/skills/$sk/SKILL.md"
    ok "skill $sk refreshed from $SIG"
  elif [ -f "$HERE/products/pvs/skills/$sk/SKILL.md" ]; then
    ok "skill $sk (bundled copy; none in $SIG)"
  else
    die "skill $sk not found in $SIG/.claude/skills or $HERE/products/pvs/skills — Audit + fix would fail for recipients"
  fi
done

# ---- 3. encrypt the pack, then zip code + team/ -----------------------
say "3/3  Encrypting environment pack"
read -r -s -p "  Passphrase (blank = generate one): " PASS; echo
if [ -z "$PASS" ]; then
  PASS="$(openssl rand -base64 24 | tr -d '/+=' | cut -c1-24)"
  GENERATED=1
else
  read -r -s -p "  Repeat passphrase: " PASS2; echo
  [ "$PASS" = "$PASS2" ] || die "passphrases differ"
  GENERATED=0
fi
# --no-xattrs/--no-mac-metadata: keep macOS attributes out (GNU tar on Linux warns on them).
COPYFILE_DISABLE=1 tar --no-xattrs --no-mac-metadata -C "$STAGE/pack" -czf - . \
  | PVS_PASS="$PASS" openssl enc -aes-256-cbc -md sha256 -pbkdf2 -iter 200000 -salt \
      -pass env:PVS_PASS -out "$STAGE/team/envpack.enc"
ok "team/envpack.enc ($(wc -c < "$STAGE/team/envpack.enc" | tr -d ' ') bytes)"

cd "$PARENT"
rm -f "$OUT"
zip -r -q "$OUT" "$PKG" \
  -x "$PKG/.env" "$PKG/logs/*" "$PKG/.venv/*" "$PKG/.git/*" "$PKG/*.pem" \
     "$PKG/*.bak" "$PKG/*.bak*" "$PKG/*/*.bak*" "$PKG/webui/*.db" \
     "$PKG/*/__pycache__/*" "$PKG/__pycache__/*" "$PKG/*.pyc" "$PKG/team/*" "*.DS_Store"
(cd "$STAGE" && mkdir -p "$PKG" && mv team "$PKG/" && zip -r -q "$OUT" "$PKG/team")

# Refuse to hand out a zip that leaks plaintext secrets.
if unzip -Z1 "$OUT" | grep -E '(^|/)\.env$|\.pem$|envs\.yml$|(^|/)logs/.+|id_rsa' ; then
  rm -f "$OUT"; die "secret-looking file ended up in the zip (listed above) — aborted"
fi

say "Built $OUT"
if [ "$GENERATED" = 1 ]; then
  printf '\n  Passphrase: \033[1m%s\033[0m\n' "$PASS"
  echo   "  (shown once — copy it now; it is not stored anywhere)"
fi
cat <<EOF

  Send the zip, and the passphrase by a SEPARATE channel. Recipient runs:
     unzip pvs_bug_factory_team.zip && cd $PKG && python3 bugfactory.py setup   (Windows: setup.cmd)
EOF
