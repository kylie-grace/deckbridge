#!/bin/sh
set -eu
PATH=/usr/bin:/bin:/usr/sbin:/sbin
export PATH
MACOS=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
APP=$(CDPATH= cd -P "$MACOS/../.." && pwd)
TARGET="$HOME/Applications/DeckBridge.app"

if [ "$APP" != "$TARGET" ] || ! "$MACOS/control" --is-installed >/dev/null 2>&1; then
    if "$MACOS/control" --install; then :; else
        result=$?
        [ "$result" -ne 10 ] || exit 0
        osascript -e 'display dialog "DeckBridge installation stopped. Existing pairing data was retained. See the package README or the DeckBridge-Freenove logs." with title "DeckBridge" buttons {"OK"} default button "OK"' >/dev/null
        exit 1
    fi
fi
if ! "$TARGET/Contents/MacOS/control" --open; then
    osascript -e 'display dialog "DeckBridge did not become ready on port 44661. Its logs will open. No other service was stopped." with title "DeckBridge" buttons {"OK"} default button "OK"' >/dev/null
    "$TARGET/Contents/MacOS/control" --logs || true
    exit 1
fi
