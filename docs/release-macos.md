# Private Mac bridge packages, revision 2

These are historical revision2 foreground-package notes. For the current Finder
app, background login service and fixed admin port44661, use
[the revision3 app guide](macos-app.md). Existing revision2 ZIPs remain unchanged.

Use the package matching the Mac: **Apple Silicon/arm64 needs macOS 26+**;
**Intel/x86_64 needs macOS 15+**. The owner’s Intel macOS 15.7.3 meets the latter
requirement. Mac launch, Bonjour discovery and actual Elgato pairing are
**not yet verified**. No Node, Rust, compiler, Homebrew or login service is needed.

## Before pairing the Intel Mac

Its installed Stream Deck 6.7.3 predates the documented Network Dock feature.
Elgato introduced Add Network Device support in 7.0.1. For this project, the
specific manual update candidate is **7.6.0**, called **7.6** on Elgato’s release
page. The DeckBridge maintainer reports pairing working on 7.6.0;7.6.1 has a
known same-computer pairing regression. This is evidence for the chosen version,
not a claim that our Macs have passed pairing.

Export/save existing profiles and preserve the current app/settings backup
before the owner installs7.6 from its official macOS link. Confirm the resulting
version is 7.6.0. Do not use an automatic latest-version update or change macOS.
This package does not install or modify the official app.
[Network Dock introduction](https://help.elgato.com/hc/en-us/articles/39330355624977-Elgato-Stream-Deck-7-0-1-Release-Notes),
[7.6 download](https://help.elgato.com/hc/en-us/articles/51156609278737-Elgato-Stream-Deck-7-6-Release-Notes),
[maintainer’s comparison](https://github.com/lukasMega/DeckBridge/issues/257#issuecomment-6703957107).

## Start on either Mac

If you already used revision1 on this same Mac: stop the old bridge with Ctrl-C,
extract revision2 into a new folder and copy only that Mac's existing **.state**
directory into the new DeckBridge-Freenove folder before launching. Finder can
show hidden files with Command-Shift-period. Keep the old folder as a backup.
Never copy another Mac's state, upload it or include it in a ZIP: it holds the
local identities and tokens. This preserves that Mac's existing pairings.

1. Verify the ZIP checksum and extract the entire folder into a writable
   location such as Desktop. Keep all its files together.
2. Double-click **Start DeckBridge.command** and keep Terminal open. Ctrl-C
   stops it. Paths containing spaces are supported.
3. Open **http://127.0.0.1:3000** on that Mac; if busy, use the WebUI port printed
   in Terminal. In Settings → Browser deck, enable **Use a phone or tablet as
   a deck**. This also enables the native touchscreen transport.
4. Select Mini3×2 or MK.2 5×3, then Pair a device to create its five-minute code.
5. In official Elgato software use Add Network Device. Revision2 enables normal
   Bonjour advertising through macOS’s existing dns-sd mechanism. The virtual
   dock should be discoverable on the normal LAN; actual Mac discovery is still
   a test. If it is not listed, enter the exact bridge IP/CORA port shown on the
   virtual card, normally 5343.

Configuration stays local on port 3000. Deck traffic uses 44660; Elgato CORA
normally uses 5343/5344. The launcher enables LAN advertising/listeners only when
the owner runs it; packaging did not start a LAN listener or change a firewall.
It does not remove quarantine, re-sign files or change security policy. Retain
any blocked-launch/network error and follow normal owner/organization policy.

## Screen Wi-Fi and two independent Mac targets

**The Macs can stay on their normal Wi-Fi.** Use a phone for initial onboarding:

1. Start both Mac bridges, create each pairing code when needed and note each
   bridge’s LAN IPv4. On the screen open Stream Deck → Setup.
2. Join the phone to the displayed Deck Setup hotspot with its displayed key;
   visit http://192.168.4.1. This supplies the screen’s normal 2.4 GHz Wi-Fi.
3. Fill Work Mac and Personal Mac separately, using the appropriate bridge
   IPv4, port 44660 and that bridge’s pairing code. Each target has its own
   saved token/configuration. Blank password/code fields retain existing values.
4. Save, close Setup, and return the phone to normal Wi-Fi. The screen now
   communicates over the normal LAN; the setup hotspot is not its daily network.
5. Use **Target** on the screen to choose Work or Personal. Two targets are saved;
   only one is active. Reopen Setup if network/target configuration must change.

Bonjour lets official Elgato find the bridge; it does not provide the screen’s
initial Wi-Fi password or automatically fill its bridge IPv4 fields. Each Mac
keeps its own Elgato profiles and local .state directory. Do not copy tokens
between Macs. Changing Mini/MK.2 reconnects the dock and may need Elgato re-pairing.

For same-host 7.6.1, a bridge on a different LAN computer is the known upstream
workaround. A shared Windows bridge needs one selected Mac app connected at a
time. It still requires a Network Dock-capable desktop app; hosting elsewhere
does not add that feature to6.7.3. No app downgrade or relay was performed here.

## Provenance, binaries and checks

Code d0dcbcfeab00440015f1d07862000b2fbe13d1b5 cherry-picks Mini onto official
release 10c279268d8e95d9306400f6aac85a207777fabf. Rust tree
5b011fba006b31ce52deda6d8473f8766888e9a8 and native FFI remain identical to that
release. The JavaScript is unchanged from the revision1 host-tested build.

Both architectures use exact native payloads from digest-verified official
v0.24.2 ZIPs. ARM uses the separate unmodified official txiki runtime. Intel
has no separate runtime asset: its original unsigned executable prefix is
copied as data at the documented txiki trailer offset, exactly matching the
declared Mach-O file end. No Mach-O bytes, load commands or signatures are patched.

Actual minimum OS: ARM native11/runtime15/HIDAPI26; Intel native10.12/runtime15/
HIDAPI14. The highest requirement determines each package’s minimum. Native
exports/dependencies, archive/manifest hashes, Unix executable permissions,
startup syntax and preserved revision1 ZIP bytes are checked. The unchanged
source previously passed typecheck,94 txiki host tests and Chrome Mini/model
regressions. These do not establish real Mac compatibility or Bonjour pairing.

BUILD_INFO.json and SHA256SUMS contain exact inputs. Reproduction tools:
scripts/extract-release-native.py --architecture arm64|x86_64,
scripts/collect-release-crate-notices.py, scripts/package-release-macos.py.
For ARM supply its official runtime ZIP; Intel uses the verified extracted prefix.
Keep frozen locks and build no-embed JS from ts/ with the recorded code version.

Notices retain DeckBridge, fonts/HID, runtime/dependencies and 21 checksum-verified
Cargo archives. jpeg-encoder’s IJG terms are from its original published fdct
header. **This software is based in part on the work of the Independent JPEG Group.**
Public-distribution clearance remains pending; these are private owner artifacts.
[Official binaries](https://github.com/lukasMega/DeckBridge/releases/tag/deckbridge-v0.24.2),
[txiki format](https://github.com/lukasMega/txiki.js-with-slim-builds/blob/slim-v26.11.0-1/src/js/run-main/index.js).
