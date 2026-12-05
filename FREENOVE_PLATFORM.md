# DeckBridge development — Freenove platform integration

This branch preserves the original project and adds a documented downstream
integration. Upstream README content remains below its entry-point link.
The guide does not change source/dependency license boundaries.

- Original source: https://github.com/lukasMega/DeckBridge
- Retained base: 502c1fb42ba068d7bbfedee493c1f7928b53eaf2
- Reviewed development head: 20c54553ba27aef3cac72600831b24dff1364284
- Qualified code checkpoint: 305ba2a02b9ea5fd63f902580c9333514d004ed1
- Root source license: MIT; dependencies/assets remain separate.

## Downstream changes and date

Modified by ESP32 Platform contributors during 2026-11-22 through 2026-12-05;
this integration/publication note was prepared 2026-12-05. Original authorship,
source history and required notices are retained.

Adds a virtual Mini 3x2 model alongside MK.2 5x3 with safe model lifecycle and browser-deck support. A physical Stream Deck is not required for the virtual browser/native client. The official Elgato application still owns actions, profiles, plugins and images.

## Build and source

Follow the original README and locked JS/Rust build setup. Match the native module to this source ABI. The separately maintained v0.24.2-based Mac packaging branch has its own FREENOVE_PLATFORM guide; do not combine native binaries and JS from different revisions.

The maintained workstation builds are recorded; a fresh external developer
machine has not been qualified. A documentation/notice-only publication commit
is not a new firmware build or physical result.

## Integration and data ownership

Elgato virtual-dock pairing and screen-to-Browser-deck authorization are distinct. Keep each computer’s state independent. Do not log tokens, publish runtime state or automatically downgrade Elgato.

On managed firmware install only a measured/checksummed ESP32-S3 raw app through
Launcher after verified current flash/SD backups and live ownership checks.
Never substitute a generated factory image, bootloader or partition table.
Use dynamic allocation rather than reserving all remaining flash for an app.

## Qualification

Host tests and Windows build; Mac use follows separate release branch.

Source inspection, host tests, successful compilation, ROM image verification
and actual hardware/owner use are distinct. Detailed pedal/update/store, second
Mac, outage/hold/profile and full-image restoration checks must not be inferred
from another result. Public binary/license clearance is separate from source
publication. No private backups, runtime pairing state or test ZIPs are included
as approved public artifacts.
