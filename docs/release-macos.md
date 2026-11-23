# Private Apple Silicon package: release ABI + Mini

This package targets **Apple Silicon with macOS 26 or newer**. It is assembled
on Windows and has **not been launched or paired on either Mac**. Host checks
are preparation, not a Mac compatibility pass. Do not change macOS or Elgato
to meet this package's requirements.

## Install and start

1. Download the private ZIP, compare its SHA-256 with the release's checksum,
   and extract the whole folder into a writable location such as your Desktop.
   Keep runtime, native, bundle.js and licenses together.
2. Confirm Apple Silicon/macOS 26+ in About This Mac. Double-click
   **Start DeckBridge.command**. Keep its Terminal window open; Ctrl-C stops it.
   No Node, Rust, compiler, Homebrew, installer or login service is required.
3. Open **http://127.0.0.1:3000** on that Mac. If 3000 is busy, the Terminal log
   shows the selected WebUI port. Configuration stays local; deck/CORA listeners
   accept the LAN. The script does not change a firewall.
4. In **Settings → Browser deck**, enable **Use a phone or tablet as a deck**.
   This transport also serves the native touchscreen. Choose Mini 3×2 or MK.2
   5×3, then **Pair a device** to obtain a single-use five-minute code.
5. On the touchscreen launch Stream Deck and open Setup. Join its displayed
   Deck Setup Wi-Fi with the displayed key; visit http://192.168.4.1.
   Enter normal 2.4 GHz LAN Wi-Fi, select Work Mac or Personal Mac and save that
   bridge Mac's LAN IPv4, deck port 44660 and pairing code. Do not use the setup
   address or 127.0.0.1 as bridge host. Close Setup to connect. Save/pair each Mac
   target independently.
6. In official Elgato software choose **Add Network Device…**. Use the exact IP
   and CORA port shown on DeckBridge's virtual-deck card, normally 5349. This is
   separate from the screen's 44660 connection/pairing code. Configure actions
   in the official app; both Connected and Elgato Paired states are required.

Only one Mac target/model is active. Use Target on the screen to switch saved
hosts. Changing Mini/MK.2 restarts the virtual dock and may require Elgato
re-pairing; each Mac's profiles stay in its own Elgato installation. No physical
Stream Deck is required. Real icons/actions/holds/pages/reconnect remain tests.

If macOS blocks launch/network access, retain the exact error and follow normal
owner/organization policy. The script does not remove quarantine, re-sign files,
change security settings, install a service or modify the official Elgato app.

## Elgato 7.6.1 condition

Upstream issue 257 remains open. Its maintainer reports that 7.6.1 rejects a
bridge on the **same computer**, including its own LAN address; the app on a
different LAN computer works. We have not tested any Elgato version here.
Do not automatically downgrade Elgato.

For 7.6.1, the simplest first route is the already host-tested Windows bridge
on the existing workstation, with official Elgato on the selected Mac. Screen
and Mac connect to that Windows host by its LAN IP/appropriate ports. Both
must reach it over the LAN. Keep the other Mac's Elgato app disconnected/quit
while switching. No DeckBridge Mac install is needed for this route.
LAN/firewall access must be configured deliberately; no listener was activated
by this package preparation.

## Provenance and checks

Original patch 305ba2a inherits a newer native ABI than official v0.24.2.
This branch starts at release 10c279268d8e95d9306400f6aac85a207777fabf and
cherry-picks only Mini. Code d0dcbcfeab00440015f1d07862000b2fbe13d1b5 preserves
the exact official Rust tree 5b011fba006b31ce52deda6d8473f8766888e9a8 and its
image-transform FFI. No native rebuild, SDK, Mach-O patch or re-signing is used.

Native libraries are extracted unchanged from the digest-verified official
v0.24.2 arm64 ZIP. The separate runtime is the unmodified official txiki
slim-v26.11.0-1 arm64 asset. Native exports/load commands and source identity
were checked. Actual Mach-O minimum OS: native 11, runtime 15, HIDAPI 26.
The highest requirement determines this package's minimum.

The new source passed typecheck, 94 focused txiki host tests and Chrome
asymmetric Mini/model lifecycle regression checks on Windows. An initial
--node invocation was unsupported by the older build script; corrected txiki
invocations passed. No Mac binary or actual Elgato pairing was exercised.

BUILD_INFO.json and SHA256SUMS record inputs/outputs. Reproduce from this branch:

    cd ts
    # Set VERSION=0.24.2-freenove.macmini.d0dcbcf and EMBED_NATIVE_LIBS=0.
    node build.mjs --no-embed
    cd ..
    python scripts/extract-release-native.py <official-mac-zip> <native-dir>
    python scripts/collect-release-crate-notices.py --help
    python scripts/package-release-macos.py --help

Preserve frozen pnpm/Cargo locks. Packaging verifies exact native/FFI identity.
Notices retain DeckBridge, font/HID, txiki/dependency and checksum-verified
Cargo license files. jpeg-encoder's IJG attribution/terms come from its original
published fdct header, not an unverified cache-local Chromium note.
**This software is based in part on the work of the Independent JPEG Group.**
Public-distribution licensing clearance remains pending; keep this private.

Primary references:
[official release](https://github.com/lukasMega/DeckBridge/releases/tag/deckbridge-v0.24.2),
[same-host issue 257](https://github.com/lukasMega/DeckBridge/issues/257#issuecomment-6763444760),
[txiki standalone format](https://github.com/lukasMega/txiki.js-with-slim-builds/blob/slim-v26.11.0-1/src/js/run-main/index.js).
