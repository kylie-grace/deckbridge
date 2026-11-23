# Native virtual-deck clients

The browser deck's existing HTTP/WebSocket interface can also serve a native
touchscreen client. CORA, official Elgato pairing and action/profile execution
remain in DeckBridge and the official Elgato software. No physical Stream Deck
is required. This document specifies the host extension; it does not claim
ESP32 hardware or macOS pairing qualification.

## Select a model on the bridge

Use Settings → Browser deck → Layout. The same loopback administration endpoint
accepts `POST /api/virtual-deck` with `{"profile":"mini"}` or
`{"profile":"mk2"}`, optionally with `"enabled":true`.
`GET /api/virtual-deck` reports the saved profile, listener and CORA ports.
This is an admin route, not exposed by the deck listener or authorized by a
deck-scoped token. A native client follows the layout from its welcome message.

Only one model is active at a time. Switching releases held keys, cancels an
unused pairing offer, closes existing clients, recreates the dock with its model
identity and reuses the listener's port. Deck client tokens stay valid. MK.2
retains the original `usb:virtual-deck-1` identity; Mini uses
`usb:virtual-deck-1:mini`. Each identity persists independently. Elgato may
require pairing the new model, and its one-dock-per-IP restriction still applies.
Profile retention and model switching require actual installed-version testing.

## Pair and connect

The default deck listener is `http://<bridge-ip>:44660`. The virtual dock's
default CORA ports are 5349/5350; the Elgato application pairs with those, while
the native client uses 44660. These are separate pairing/connection states.

Create a pairing offer in the bridge UI, then send
`POST /deck/api/pair` with JSON such as
`{"shortCode":"123456","name":"Freenove touchscreen"}`. The response contains
`token` and `deviceId`. Store the secret token per target host, never in logs.
Tokens have deck scope only and can be revoked.

Connect `ws://<bridge-ip>:44660/deck/ws` and send:

```json
{"t":"hello","v":1,"token":"<saved-token>","clientId":"<stable-client-id>","now":1234}
```

`now` is monotonic milliseconds, not wall-clock time. Send nothing else before
welcome. Version remains 1: the additions below are optional fields.

## Layout, images and orientation

MK.2 welcome retains the original shape:

```json
{
  "t":"welcome","v":1,
  "layout":{"profile":"mk2","columns":5,"rows":3,"keyCount":15,"rotate":180},
  "brightness":100,"paired":false,"deviceName":"Freenove touchscreen"
}
```

Mini welcome:

```json
{
  "t":"welcome","v":1,
  "layout":{
    "profile":"mini","columns":3,"rows":2,"keyCount":6,"rotate":0,
    "imageTransform":{"rotate":90,"flipH":true}
  },
  "brightness":100,"paired":false,"deviceName":"Freenove touchscreen"
}
```

`imageTransform`, when present, replaces legacy `rotate`. Apply its rotation
clockwise first, then horizontal reflection in the output display axes. When
absent, apply legacy `rotate` with no reflection. CSS equivalent for Mini:
`scaleX(-1) rotate(90deg)`; CSS evaluates transforms right to left.
These operations undo Elgato's pre-orientation; do not rotate the touch grid or
reorder key indices.

Binary image messages have four header bytes then the complete encoded image:

| Byte | Meaning |
| --- | --- |
| 0 | `0x01`, key image |
| 1 | zero-based row-major key index |
| 2 | `0` JPEG, `1` BMP |
| 3 | reserved zero |
| 4 onward | encoded image bytes |

MK.2 images are 72×72 JPEG. Mini images are 80×80 uncompressed 24-bit BGR BMP
(19,254 bytes including its 54-byte BMP header). Decode BMP's own bottom-up row
order before applying the layout transform; it is independent of that transform.
Keep icons square when scaling into the display's button cells. Enforce bounded
image/dimension limits in a native implementation rather than allocating from
unchecked payload sizes.

The bridge forwards original CORA bytes without transcoding. On each connection
it sends the latest per-key snapshot after welcome. Other text messages include
`clear` with `k`, `brightness` with `level` and `paired` with `value`.
The latter indicates the official Elgato session, not merely native connectivity.

## Input, flow control and reconnect

Send `{"t":"key","k":5,"s":"down","now":2000}` followed by `s:"up"` when
released. Hold means one down until one up; never queue touches while disconnected.
Send `{"t":"releaseAll","now":2001}` on suspension/target changes and
`{"t":"ping","now":3000}` approximately once a second. Pong echoes `now`.
The server releases held keys after 3.5 seconds without a message.

ACK full binary messages with `{"t":"ack","n":1}`, where `n` counts all binary
messages received on this connection. Six frames may be in flight; pending
updates retain only the newest frame per key. ACK after safe ownership of the
complete frame, then decode without blocking networking. The 60 messages/second
client budget includes ACK, key and ping messages, so native clients should
batch cumulative ACKs at a bounded cadence. Reset the count on reconnect.

A model restart sends:

```json
{"t":"bye","reason":"upgrade","reconnect":true}
```

For this explicit model-restart hint, clear local holds and old image state,
close/reconnect with bounded backoff, reuse the token and accept the next
authoritative welcome layout. An `upgrade` without `reconnect:true` means
protocol mismatch and remains terminal. Unauthorized/revoked credentials remain
terminal even if a malformed peer also sends a reconnect hint.

Legacy v1 clients that only understand rotate 0/180 can continue using MK.2.
They must be updated to display Mini's optional transform correctly and to
honor model restart hints; old browser pages may require one reload.

## Verification scope

Focused host tests cover Mini BMP forwarding/layout, the actual Elgato
pre-orientation table, distinct persistent identities, held-key release and key
bounds, reconnect-versus-protocol-failure behavior, and the host layout selector.
The browser regression decodes an asymmetric 80×80 BMP and applies the grid's
computed CSS matrix, checking known upright corner colors. This verifies the
browser path, not the physical ESP32 or either Mac's Elgato installation.

On the Windows development host, Node 24.22.1/pnpm 12.21.0 passed TypeScript,
focused Oxlint/ESLint and 65 Node-adapter tests (driver/identity 10, protocol
logic 17, client 23, hub 15). The Chrome 157 client regression suite passed,
including the asymmetric BMP and model-switch checks. Build/run a focused test
from `ts/` with `node build.mjs --test <name> --node` then
`node dist/test-node/<name>.mjs`; the browser suite is
`node scripts/test-client.mjs` with `CHROME_BIN` set. Keep all temporary profiles,
caches and test artifacts on the approved development volume.

Subsequent Windows qualification provisioned the pinned txiki runtime and built
native/tray libraries from locked source. All 94 focused txiki tests now pass,
including `deck-auth`, `deck-server` and `virtual-dock` HTTP/persistence/model
lifecycle tests; 37 native Rust tests also pass. The standalone Windows executable
passed real localhost HTTP/WS pairing, Mini→MK.2 switching with a retained token,
revocation and scope separation. Actual socket bindings were verified loopback
only, and the test process was stopped. See [Windows build](windows-build.md).

Official Elgato pairing/actions/profiles on both Macs, real FM1 connectivity and
physical ESP32 application qualification remain owner-run/manual pending.
These Windows tests do not establish Mac or physical-device compatibility.
The [Mac handoff](macos-handoff.md) records why the current official release's
native dylib cannot be mixed with this newer source and gives the manual route.
