#!/bin/sh
set -eu
PATH=/usr/bin:/bin:/usr/sbin:/sbin
export PATH
umask 077
MACOS=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
APP=$(CDPATH= cd -P "$MACOS/../.." && pwd)
LABEL=xyz.katrax.deckbridge-freenove
OWNER=katrax.deckbridge-freenove.v1
TARGET="$HOME/Applications/DeckBridge.app"
SUPPORT="$HOME/Library/Application Support/DeckBridge-Freenove"
STATE="$SUPPORT/state"
LOGS="$HOME/Library/Logs/DeckBridge-Freenove"
AGENTS="$HOME/Library/LaunchAgents"
AGENT="$AGENTS/$LABEL.plist"
DOMAIN="gui/$(id -u)"
JOB="$DOMAIN/$LABEL"
MANIFEST=Contents/Resources/PAYLOAD-SHA256SUMS

fail() { printf '%s\n' "$1" >&2; exit 1; }
plain_dir() { [ ! -L "$1" ] && { [ ! -e "$1" ] || [ -d "$1" ]; } || fail 'Refusing a linked or non-directory installation path.'; }
check_parents() {
    for dir in "$HOME/Applications" "$HOME/Library" "$HOME/Library/Application Support" "$SUPPORT" "$STATE" "$HOME/Library/Logs" "$LOGS" "$AGENTS"; do plain_dir "$dir"; done
    [ ! -L "$TARGET" ] && [ ! -L "$AGENT" ] || fail 'Refusing a linked app or LaunchAgent.'
}
safe_tree() {
    [ -d "$1" ] && [ ! -L "$1" ] || fail 'Expected a regular app/state directory.'
    bad=$(find "$1" ! -type d ! -type f -print) || fail 'Could not inspect package files.'
    [ -z "$bad" ] || fail 'Symlinks or special files are not allowed.'
    find "$1" -exec sh -c 'for p do c=$(printf %s "$p" | LC_ALL=C tr -d "\001-\037\177"); [ "$p" = "$c" ] || exit 1; done' sh {} + || fail 'Control characters in file paths are not allowed.'
}
owned_app() {
    [ -d "$1" ] && [ ! -L "$1" ] || fail 'Existing app is not an owned DeckBridge directory.'
    [ -f "$1/Contents/Resources/INSTALLATION-OWNER" ] || fail 'Refusing an unrelated app.'
    [ "$(cat "$1/Contents/Resources/INSTALLATION-OWNER")" = "$OWNER" ] || fail 'Refusing an unrelated app.'
    [ "$(plutil -extract CFBundleIdentifier raw -o - "$1/Contents/Info.plist")" = "$LABEL" ] || fail 'App identifier differs.'
}
verify_app() {
    root=$1
    safe_tree "$root"
    owned_app "$root"
    [ -f "$root/$MANIFEST" ] || fail 'Package manifest is missing.'
    listed=$(
        while IFS= read -r line || [ -n "$line" ]; do
            digest=${line%%  *}; relative=${line#*  }
            [ "${#digest}" -eq 64 ] && [ "$relative" != "$line" ] || fail 'Invalid manifest record.'
            case "$digest" in (*[!0-9a-f]*) fail 'Invalid manifest digest.' ;; esac
            case "$relative" in (Contents/*) ;; (*) fail 'Manifest path escapes the app.' ;; esac
            case "/$relative/" in (*/../*|*/./*|*//*|*\\*) fail 'Non-canonical manifest path.' ;; esac
            [ "$relative" != "$MANIFEST" ] && [ -f "$root/$relative" ] && [ ! -L "$root/$relative" ] || fail 'Manifest file is invalid.'
            actual=$(shasum -a 256 "$root/$relative") || fail 'Could not hash package.'
            [ "${actual%% *}" = "$digest" ] || fail 'Package checksum mismatch.'
            printf '%s\n' "$relative"
        done < "$root/$MANIFEST"
    ) || fail 'Package verification failed.'
    [ -n "$listed" ] || fail 'Empty package manifest.'
    [ -z "$(printf '%s\n' "$listed" | sort | uniq -d)" ] || fail 'Duplicate manifest path.'
    actual=$(CDPATH= cd -P "$root" && find . -type f -print) || fail 'Could not list app.'
    actual=$(printf '%s\n' "$actual" | sed 's#^\./##' | grep -v -x "$MANIFEST" | sort)
    [ "$actual" = "$(printf '%s\n' "$listed" | sort)" ] || fail 'Unlisted package files are not allowed.'
}
owned_agent() {
    [ -f "$AGENT" ] && [ ! -L "$AGENT" ] || fail 'Owned LaunchAgent is missing.'
    [ "$(plutil -extract Label raw -o - "$AGENT")" = "$LABEL" ] || fail 'Refusing an unrelated LaunchAgent.'
    [ "$(plutil -extract ProgramArguments.0 raw -o - "$AGENT")" = /bin/sh ] || fail 'LaunchAgent command differs.'
    [ "$(plutil -extract ProgramArguments.1 raw -o - "$AGENT")" = "$TARGET/Contents/MacOS/service" ] || fail 'LaunchAgent path differs.'
}
private_dirs() {
    check_parents
    mkdir -p "$SUPPORT" "$STATE" "$LOGS"
    chmod 700 "$SUPPORT" "$STATE" "$LOGS"
    for name in stdout.log stderr.log; do
        [ ! -L "$LOGS/$name" ] && { [ ! -e "$LOGS/$name" ] || [ -f "$LOGS/$name" ]; } || fail 'Linked log file refused.'
        touch "$LOGS/$name"; chmod 600 "$LOGS/$name"
    done
}
xml() { printf %s "$1" | sed -e 's/\&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' -e 's/"/\&quot;/g'; }
write_agent() {
    mkdir -p "$AGENTS"
    temp=$(mktemp "$AGENTS/.deckbridge.XXXXXX")
    cat > "$temp" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>$LABEL</string>
<key>ProgramArguments</key><array><string>/bin/sh</string><string>$(xml "$TARGET/Contents/MacOS/service")</string></array>
<key>WorkingDirectory</key><string>$(xml "$TARGET/Contents/Resources/bridge")</string>
<key>RunAtLoad</key><true/><key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
<key>ThrottleInterval</key><integer>10</integer><key>ProcessType</key><string>Background</string>
<key>StandardOutPath</key><string>$(xml "$LOGS/stdout.log")</string>
<key>StandardErrorPath</key><string>$(xml "$LOGS/stderr.log")</string>
</dict></plist>
EOF
    plutil -lint "$temp" >/dev/null
    chmod 600 "$temp"
    mv "$temp" "$AGENT"
}
start_job() {
    check_parents; verify_app "$TARGET"; owned_agent
    private_dirs
    # launchd remembers disabled labels even after their plist is removed.
    launchctl enable "$JOB"
    if ! launchctl print "$JOB" >/dev/null 2>&1; then
        if lsof -nP -iTCP:44661 -sTCP:LISTEN -t >/dev/null 2>&1; then fail 'Port 44661 is occupied; no unrelated process was stopped.'; fi
        launchctl bootstrap "$DOMAIN" "$AGENT"
    fi
    launchctl kickstart "$JOB"
}
stop_job() { owned_agent; launchctl bootout "$JOB" >/dev/null 2>&1 || true; }
backup_app() {
    owned_app "$TARGET"; safe_tree "$TARGET"
    backup="$HOME/Applications/DeckBridge.$1.$(date -u +%Y%m%dT%H%M%SZ).$$.app"
    [ ! -e "$backup" ] || fail 'Backup path already exists.'
    mv "$TARGET" "$backup"
}
install_app() {
    verify_app "$APP"; check_parents
    [ ! -e "$TARGET" ] || owned_app "$TARGET"
    if [ -e "$AGENT" ]; then owned_agent; else
        ! launchctl print "$JOB" >/dev/null 2>&1 || fail 'An unowned login job already uses this label.'
    fi
    # Consent is enforced here too, so direct maintenance invocation cannot
    # silently clear quarantine. Cancellation precedes all directory creation.
    if ! osascript -e 'display dialog "Install DeckBridge for your user account? This copies the verified app to ~/Applications/DeckBridge.app, installs a login background service, and keeps pairing/settings in ~/Library/Application Support/DeckBridge-Freenove. Install and Trust removes quarantine only from that verified copied app so its bundled helpers can run. It does not change global Gatekeeper settings. Quit any older DeckBridge first." with title "Install DeckBridge" buttons {"Cancel", "Install and Trust"} default button "Install and Trust" cancel button "Cancel"' >/dev/null; then
        exit 10
    fi
    mkdir -p "$HOME/Applications" "$SUPPORT"
    lock="$SUPPORT/.installer-lock"
    mkdir "$lock" 2>/dev/null || fail 'Another install is active; no files were replaced.'
    trap 'rmdir "$lock" 2>/dev/null || true' EXIT
    trap 'exit 1' HUP INT TERM
    stage=$(mktemp -d "$HOME/Applications/.DeckBridge-install.XXXXXX")
    ditto "$APP" "$stage/DeckBridge.app"
    verify_app "$stage/DeckBridge.app"
    if [ -n "${IMPORT_STATE:-}" ] && [ ! -e "$STATE" ]; then
        old=${IMPORT_STATE%/}
        [ "$(basename "$old")" = .state ] || old="$old/.state"
        safe_tree "$old"
        [ -f "$old/settings.json" ] || fail 'Choose a previous revision2 .state folder or its parent.'
        imported=$(mktemp -d "$SUPPORT/.state-import.XXXXXX")
        ditto "$old" "$imported/state"
        safe_tree "$imported/state"
        [ ! -e "$STATE" ] || fail 'Existing state was retained; import refused.'
        mv "$imported/state" "$STATE"; rmdir "$imported"
    fi
    if [ -e "$AGENT" ]; then stop_job; fi
    if [ -e "$TARGET" ]; then backup_app backup; fi
    mv "$stage/DeckBridge.app" "$TARGET"; rmdir "$stage"
    verify_app "$TARGET"
    # Only the explicitly approved, copied, checksum-verified package is trusted.
    attributes=$(xattr -r "$TARGET") || fail 'Could not inspect copied app quarantine.'
    if printf '%s\n' "$attributes" | grep -q 'com.apple.quarantine'; then
        xattr -dr com.apple.quarantine "$TARGET" || fail 'Could not trust this copied app; use macOS Open Anyway.'
    fi
    verify_app "$TARGET"
    private_dirs; write_agent; start_job
}

[ "$(uname -s)" = Darwin ] || fail 'This installer runs only on macOS.'
[ "$(uname -m)" = '@@ARCH@@' ] || fail 'Use the package matching this Mac architecture.'
major=$(sw_vers -productVersion | cut -d. -f1)
case "$major" in ''|*[!0-9]*) fail 'Could not determine macOS version.' ;; esac
[ "$major" -ge @@MINOS@@ ] || fail 'This package requires macOS @@MINOS@@ or newer.'
case "${1:---status}" in
    --verify) verify_app "$APP" ;;
    --is-installed) check_parents; owned_app "$TARGET"; owned_agent ;;
    --install)
        IMPORT_STATE=
        if [ "${2:-}" = --import-state ] && [ "$#" -eq 3 ]; then IMPORT_STATE=$3;
        elif [ "$#" -ne 1 ]; then fail 'Use --install [--import-state /path/to/old/.state].'; fi
        install_app ;;
    --prepare-run)
        [ "$APP" = "$TARGET" ] || fail 'Run the installed app, not a downloaded helper.'
        verify_app "$TARGET"; private_dirs
        ! lsof -nP -iTCP:44661 -sTCP:LISTEN -t >/dev/null 2>&1 || fail 'Port 44661 is occupied; no other process was stopped.' ;;
    --start|--enable) start_job ;;
    --stop) check_parents; owned_app "$TARGET"; stop_job ;;
    --disable) check_parents; owned_app "$TARGET"; owned_agent; launchctl disable "$JOB"; stop_job ;;
    --restart) check_parents; owned_app "$TARGET"; stop_job; start_job ;;
    --status)
        check_parents; owned_app "$TARGET"; owned_agent
        info=$(launchctl print "$JOB") || fail 'DeckBridge login service is not loaded.'
        printf '%s\n' "$info" | awk '/^[[:space:]]*(state|pid|last exit code) =/ { print }' ;;
    --open)
        start_job
        ready=false
        for attempt in 1 2 3 4 5 6 7 8 9 10; do
            pid=$(launchctl print "$JOB" 2>/dev/null | awk '/^[[:space:]]*pid = [0-9]+/ { print $3; exit }')
            case "$pid" in ''|*[!0-9]*) pid= ;; esac
            if [ -n "$pid" ] && lsof -nP -a -p "$pid" -iTCP:44661 -sTCP:LISTEN -t >/dev/null 2>&1 &&
                curl -fsS --connect-timeout 1 --max-time 2 -o /dev/null http://127.0.0.1:44661/ 2>/dev/null; then ready=true; break; fi
            sleep 1
        done
        [ "$ready" = true ] || fail 'Admin page did not become ready; check logs.'
        open http://127.0.0.1:44661/ ;;
    --logs) check_parents; [ -d "$LOGS" ] || fail 'No logs yet.'; open "$LOGS" ;;
    --uninstall)
        check_parents; owned_app "$TARGET"; owned_agent
        stop_job; launchctl disable "$JOB"; rm -f "$AGENT"; backup_app uninstalled
        printf '%s\n' 'Login service removed; app backed up. Pairing state and logs were retained.' ;;
    *) fail 'Use --open, --start, --stop, --disable, --enable, --restart, --status, --logs, --uninstall or --verify.' ;;
esac
