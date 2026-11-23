# Private Mac app package, revision 4

R4 fixes the identified R3 control line47 shell syntax error. Exactly three
runtime pattern lines change to the balanced form supported by Apple's shell.
The owner ran that exact correction in memory on the work Mac and reported
verification exit0; no installation occurred during the check. This is scoped
evidence for parsing/resource verification, not a passed full Mac installation.
Other wrappers, native binaries, JS, ports and login behavior remain unchanged.

Owner instructions and downloads: [Mac setup](https://gitea.katrax.xyz/katrax/esp32-platform/src/branch/main/docs/MAC_SETUP.md).
This app replaces the revision2 foreground `.command` workflow. Its fixed admin
URL is **http://127.0.0.1:44661**, leaving LiteLLM's port3000 alone. Native screen
transport stays44660 and Elgato CORA normally5343/5344. Mac execution, Gatekeeper,
background login, Bonjour and official pairing remain owner qualification.

## Install and everyday use

Open the extracted **DeckBridge.app**. If blocked, use Apple's per-app
**Privacy & Security → Open Anyway**, then reopen it. The **Install and Trust**
dialog describes the user app, login service, external state and scoped trust
change before any installation directory is created. Cancel makes no changes.

Installation verifies the complete regular-file manifest, stages and re-verifies
the app, backs up only an existing app with this ownership marker/bundle ID,
then trusts only its verified `~/Applications/DeckBridge.app` copy by clearing
`com.apple.quarantine` there. It does not disable Gatekeeper globally, use sudo,
modify Elgato or establish a Developer ID signature/notarization. The last two
are required for a standard trusted public distribution. This is an explicit
private-build trust action, not a claim of Apple's approval or code authenticity.

The per-user `xyz.katrax.deckbridge-freenove` LaunchAgent starts at login with
RunAtLoad and restart-on-failure/10s throttling. Its runner execs the foreground
bridge; no Terminal is involved. Open the installed app to start/open settings.
The admin opener checks the owned job's listener before opening44661; it does
not stop a conflicting service. It enables the label before bootstrap so a
previously disabled/uninstalled service can be re-enabled. No auto-fallback to3000.

State stays at `~/Library/Application Support/DeckBridge-Freenove/state` and
survives app updates and uninstall. Logs are in `~/Library/Logs/DeckBridge-Freenove`;
upstream size-rotated bridge logs also remain in the state directory. Tokens and
state must never be packaged/uploaded or copied between Macs.

## Previous revision2 pairing state

Quit the old bridge with Ctrl-C first. If no new state exists, run the downloaded
app's control with this Mac's old `.state` path (or its parent) before using the
ordinary app installer. This shows the same Install and Trust consent dialog:

```sh
"/path/to/extracted/DeckBridge.app/Contents/MacOS/control" --install --import-state "/path/to/old/DeckBridge-Freenove/.state"
```

Import refuses symlinks/special files, requires the expected settings file and
never replaces an existing destination state. Existing old folders are retained.
If the new app was already used, retain both state directories and investigate
locally rather than overwriting identities. Do not paste state in reports.

## Maintenance

These are occasional local commands; daily use needs no Terminal:

```sh
"$HOME/Applications/DeckBridge.app/Contents/MacOS/control" --status
"$HOME/Applications/DeckBridge.app/Contents/MacOS/control" --stop
"$HOME/Applications/DeckBridge.app/Contents/MacOS/control" --disable
"$HOME/Applications/DeckBridge.app/Contents/MacOS/control" --enable
"$HOME/Applications/DeckBridge.app/Contents/MacOS/control" --restart
"$HOME/Applications/DeckBridge.app/Contents/MacOS/control" --logs
"$HOME/Applications/DeckBridge.app/Contents/MacOS/control" --uninstall
```

Stop unloads the current job; it may load at next login. Disable also suppresses
login startup. Enable re-enables/starts it. Uninstall removes only the identified
LaunchAgent and moves the owned app to a unique backup; state/logs remain.

## Reproduce and qualify

Run `scripts/package-macos-app.py --base-zip <immutable revision2 ZIP>
--architecture arm64|x86_64 --output <new F: output directory>
--mac-preflight <recorded owner read-only proof JSON>` from the approved
environment. The input archive digest and every input file are checked. Native
runtime/libraries, Mini JavaScript, original provenance and all license notices
remain byte-identical. The app adds three shell wrappers, Info.plist, owner
marker, metadata and complete SHA256 manifest. Commit source before packaging.

Use `scripts/test-macos-app.py` to inspect both produced archives, manifests,
CPU/OS metadata, executable permissions, no packaged user state, preserved input
bytes and shell syntax. Mocked lifecycle tests exercise wrappers without claiming
actual macOS APIs. Record those separately from owner Gatekeeper/login/network
tests. No signing keys/certificates or Mac SDKs are part of this Windows build.

For direct pairing on the same Mac, upstream still reports7.6.1 failure and
7.6.0 recovery. A relay is an alternative with extra infrastructure; the newer
Apple-container route is outside these pinned binaries. Follow the current
owner guide before changing Elgato, and preserve profiles first. Full installation
and pairing on both Macs remain untested; the work Mac's corrected read-only
control check passed. [Upstream report](https://github.com/lukasMega/DeckBridge/issues/257).
