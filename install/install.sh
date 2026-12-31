#!/bin/sh
# Installs the support agent for this user: no administrator rights, nothing outside one folder,
# no other packages needed.
#   sh install.sh              install and start the setup
#   sh install.sh --check      only look whether this computer has everything
#   sh install.sh --no-setup   only install
# The folder is ~/support-agent, or SUPPORT_AGENT_HOME. To remove the program, delete that folder
# after "support-agent undo".
set -u

UV_VERSION=@UV_VERSION@
HERE=$(cd "$(dirname "$0")" && pwd)
HOME_FOLDER=${SUPPORT_AGENT_HOME:-$HOME/support-agent}
case $HOME_FOLDER in /*) ;; *) HOME_FOLDER=$(pwd)/$HOME_FOLDER ;; esac
APP=$HOME_FOLDER/app
UV=$APP/bin/uv
PY=$APP/venv/bin/python
START=$HOME_FOLDER/support-agent
LOG=$HOME_FOLDER/install.log
NEEDED_MB=600
# A path with a space must still work after copying.
shown() { case $1 in *[!A-Za-z0-9_./-]*) printf "'%s'" "$1" ;; *) printf '%s' "$1" ;; esac; }
AGAIN="Then run this again: sh $(shown "$HERE/install.sh")"
problems=0

say() { printf '%s\n' "$@"; }
note() { [ ! -d "$HOME_FOLDER" ] || printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >>"$LOG" 2>/dev/null; }
ok() { say "  ok  $*"; }
problem() { # code, text, next step
  problems=$((problems + 1))
  note "problem: $1"
  say "  X   $2" "      -> $3"
}
stop() { # code, text, next step
  note "stopped: $1"
  say "" "Stopped: $2" "Next: $3"
  [ ! -f "$LOG" ] || say "Log: $LOG"
  exit 1
}
has() { command -v "$1" >/dev/null 2>&1; }

if has sha256sum; then check_sums() { sha256sum -c - >/dev/null 2>&1; }
else check_sums() { shasum -a 256 -c - >/dev/null 2>&1; }; fi
if has curl; then
  load() { curl --fail --silent --show-error --location --proto '=https' --retry 3 --connect-timeout 20 -o "$2" "$1"; }
  reach() { curl --silent --head --proto '=https' --connect-timeout 15 -o /dev/null "$1" 2>/dev/null; }
  is_trust() { [ "$1" = 60 ] || [ "$1" = 77 ]; }
else
  # wget knows this setting only in small letters.
  [ -z "${HTTPS_PROXY:-}" ] || export https_proxy="${https_proxy:-$HTTPS_PROXY}"
  load() { wget --quiet --https-only --tries=3 --timeout=20 -O "$2" "$1"; }
  # wget also fails for an answer such as 404; only its codes 1 to 5 and 7 mean "not reached".
  reach() { wget --quiet --https-only --tries=1 --timeout=15 --spider "$1" 2>/dev/null || { code=$?; [ "$code" -ge 6 ] || return "$code"; }; }
  is_trust() { [ "$1" = 5 ]; }
fi

# ---------------------------------------------------------------- what this computer must have

target='' sum=''
find_system() {
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) target=x86_64-unknown-linux-gnu sum=@SUM_LINUX_X64@ ;;
    Linux-aarch64 | Linux-arm64) target=aarch64-unknown-linux-gnu sum=@SUM_LINUX_ARM@ ;;
    Darwin-arm64) target=aarch64-apple-darwin sum=@SUM_MAC_ARM@ ;;
    Darwin-x86_64) target=x86_64-apple-darwin sum=@SUM_MAC_X64@ ;;
  esac
}

examine() {
  say "Looking at this computer"
  find_system
  if [ -z "$target" ]; then
    problem system "This kind of computer is not supported: $(uname -s) $(uname -m)" "Use Windows, macOS, or Linux on x86_64 or ARM64."
  elif ls /lib/ld-musl-* >/dev/null 2>&1; then
    problem musl "This Linux uses musl, for example Alpine" "Use a Linux with glibc, such as Debian, Ubuntu or Fedora."
  else ok "$(uname -s) $(uname -m)"; fi

  if [ "$(id -u)" = 0 ] && [ -z "${SUPPORT_AGENT_ALLOW_ROOT:-}" ]; then
    problem root "This runs as root" "Run it without sudo, as the person who will use Claude."
  fi

  if mkdir -p "$HOME_FOLDER" 2>/dev/null && [ -w "$HOME_FOLDER" ]; then
    free=$(df -Pm "$HOME_FOLDER" | awk 'NR == 2 { print $4 }')
    if [ "$free" -ge "$NEEDED_MB" ]; then ok "$HOME_FOLDER can be written, $free MB are free"
    else problem space "Only $free MB are free for $HOME_FOLDER" "Make $NEEDED_MB MB free, or choose another disk: SUPPORT_AGENT_HOME=/other/folder sh install.sh"; fi
  else problem folder "$HOME_FOLDER cannot be written" "Choose another folder: SUPPORT_AGENT_HOME=/other/folder sh install.sh"; fi

  missing=
  for tool in tar gzip awk; do has $tool || missing="$missing $tool"; done
  has curl || has wget || missing="$missing curl"
  has sha256sum || has shasum || missing="$missing coreutils"
  if [ -n "$missing" ]; then
    if has apt-get; then how="sudo apt-get install -y$missing ca-certificates"
    elif has dnf; then how="sudo dnf install -y$missing"
    else how="Install with your system's package manager:$missing"; fi
    problem tools "Basic programs are missing:$missing" "$how"
  else
    ok "All needed programs are there"
    if [ -f "$HERE/SHA256SUMS" ] && (cd "$HERE" && check_sums <SHA256SUMS); then ok "This package is complete and unchanged"
    else problem package "Files of this package are damaged or were changed" "Unpack the package again from the original file."; fi
    for place in github.com pypi.org files.pythonhosted.org; do
      reach "https://$place/" && continue
      if is_trust $?; then problem certificate "The certificate of $place is not trusted here" "Install the package ca-certificates. If your company checks HTTPS traffic, name its certificate file: export SSL_CERT_FILE=/path/company.pem"
      else problem reach "$place cannot be reached" "Check the internet connection. Behind a company proxy: export HTTPS_PROXY=http://proxy:port"; fi
    done
  fi
  if has claude; then ok "Claude Code is installed"
  else say "  !   Claude Code was not found; the installation works without it" "      -> For later: https://code.claude.com/docs/en/setup"; fi
}

# ---------------------------------------------------------------- the steps

# A step looks first whether it can start, works then, and looks at the result.
step() { # name, text when done, next step after a failure; functions: NAME_ready NAME_work NAME_verify
  note "step $1"
  "$1_ready" >>"$LOG" 2>&1 || stop "$1-not-ready" "\"$2\" cannot start, because an earlier step is not complete." "$AGAIN"
  "$1_verify" >>"$LOG" 2>&1 && [ "$1" != packages ] && [ "$1" != start ] && { ok "$2 (already there)"; return; }
  "$1_work" >>"$LOG" 2>&1 || stop "$1" "\"$2\" was not reached." "$3 $AGAIN"
  "$1_verify" >>"$LOG" 2>&1 || stop "$1-result" "\"$2\" was checked and is not right." "$3 $AGAIN"
  note "step $1 done"
  ok "$2"
}
NET="Check the internet connection."

uv_ready() { [ -n "$target" ] && [ -w "$HOME_FOLDER" ]; }
uv_verify() { [ -x "$UV" ] && [ "$("$UV" --version | cut -d' ' -f2)" = "$UV_VERSION" ]; }
uv_work() {
  mkdir -p "$APP/bin" &&
    load "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-$target.tar.gz" "$APP/uv.tar.gz" || return 1
  # A file with another checksum is never unpacked.
  printf '%s  %s\n' "$sum" "$APP/uv.tar.gz" | check_sums || { echo "wrong checksum"; rm -f "$APP/uv.tar.gz"; return 1; }
  tar -xzf "$APP/uv.tar.gz" -C "$APP/bin" --strip-components=1 "uv-$target/uv" && rm -f "$APP/uv.tar.gz"
}

python_ready() { uv_verify; }
python_verify() { [ "$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])')" = @PYTHON@ ]; }
python_work() { "$UV" venv --quiet --clear --python @PYTHON@ "$APP/venv"; }

packages_ready() { python_verify; }
packages_work() {
  "$UV" pip install --quiet --python "$PY" --require-hashes --only-binary :all: -r "$HERE/third-party.txt" &&
    "$UV" pip install --quiet --python "$PY" --no-deps --no-index --reinstall "$HERE"/packages/*.whl
}
packages_verify() { "$UV" pip check --python "$PY" && "$PY" -c 'import saf_setup.cli, saf_mcp_server.server'; }

start_ready() { packages_verify; }
start_work() {
  # Only a helpdesk with a part for its server has this folder. Another one's stays as it is.
  if [ -d "$HERE/server" ]; then rm -rf "$APP/server" && cp -R "$HERE/server" "$APP/server" || return 1; fi
  cat >"$START" <<EOF && chmod 755 "$START"
#!/bin/sh
export SUPPORT_AGENT_HOME="$HOME_FOLDER" SUPPORT_AGENT_COMMAND="$START" SUPPORT_AGENT_SERVER_FILES="$APP/server"
if ! [ -x "$PY" ] || ! [ -f "$APP/venv/lib/python@PYTHON@/site-packages/saf_setup/cli.py" ]; then
  echo "support-agent: files of the program are missing." >&2
  echo "Next: install it again from the package: sh install.sh" >&2
  exit 1
fi
exec "$PY" -m saf_setup.cli "\$@"
EOF
}
start_verify() { { [ ! -d "$HERE/server" ] || [ -f "$APP/server/setup.php" ]; } && "$START" --help; }

# ----------------------------------------------------------------

mode=${1:-}
case "$mode" in '' | --check | --no-setup) ;; *) stop usage "not understood: $mode" "sh install.sh, sh install.sh --check or sh install.sh --no-setup" ;; esac
examine
[ "$problems" = 0 ] || stop preconditions "$problems problem(s) found; nothing was installed." "Solve the points marked with X. $AGAIN"
[ "$mode" != --check ] || { say "" "Everything is ready. Next: sh $(shown "$HERE/install.sh")"; exit 0; }

export UV_CACHE_DIR="$APP/cache" UV_PYTHON_INSTALL_DIR="$APP/python" UV_NO_CONFIG=1 UV_PYTHON_PREFERENCE=only-managed
unset VIRTUAL_ENV PYTHONPATH PYTHONHOME
say "" "Installing, a few minutes at the first time"
step uv "The helper program uv $UV_VERSION is loaded" "$NET"
step python "Python @PYTHON@ is installed, only for this program" "$NET"
step packages "All packages are installed and fit together" "$NET"
step start "The program starts" "Send the log to the person who gave you this package."
"$UV" cache clean --quiet >>"$LOG" 2>&1
say "" "Installed: $START"
if [ "$mode" = --no-setup ]; then say "Next: $(shown "$START") setup --helpdesk @HELPDESK@"; exit 0; fi
exec "$START" setup --helpdesk @HELPDESK@
