#!/bin/sh
set -eu
PATH=/usr/bin:/bin:/usr/sbin:/sbin
export PATH
umask 077
MACOS=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
APP=$(CDPATH= cd -P "$MACOS/../.." && pwd)
"$MACOS/control" --prepare-run
BRIDGE="$APP/Contents/Resources/bridge"
STATE="$HOME/Library/Application Support/DeckBridge-Freenove/state"
export DECKBRIDGE_NATIVE_LIB="$BRIDGE/native/libdeckbridge_native.dylib"
export HIDAPI_LIB="$BRIDGE/native/libhidapi.dylib"
export DECKBRIDGE_CACHE_DIR="$STATE"
export DECKBRIDGE_NO_DAILY_PING=1 DECKBRIDGE_NO_EXTENSIONS=1
export DECKBRIDGE_DECK_PORT=44660
unset DECKBRIDGE_NO_MDNS DECKBRIDGE_BIND
cd "$BRIDGE"
exec "$BRIDGE/runtime/tjs" run "$BRIDGE/bundle.js" run --headless --webui-port 44661 --cache-dir "$STATE" --no-daily-ping --no-extensions
