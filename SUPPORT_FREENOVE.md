# Support: DeckBridge development for Freenove

[Maintained repository](https://github.com/kylie-grace/deckbridge) · [Platform handbook](https://github.com/kylie-grace/freenove-app-deck)

Report this edition's changes in [this maintained repository](https://github.com/kylie-grace/deckbridge/issues) when its Issues feature is enabled.

The original upstream authors are credited in [the front page](README.md); they are not responsible for this downstream hardware/platform integration. Use [the fork bug-report template](.github/ISSUE_TEMPLATE/freenove.md) and read [the component guide](FREENOVE_PLATFORM.md) first.

**Recorded qualification:** Host tests and Windows build; Mac use follows separate release branch

## Information that makes a report useful

- Exact board/model and visible revision, or say unknown; do not post a serial/MAC identifier.
- Full source commit/branch, build flags, tool/core/dependency versions, and raw image SHA256 if relevant.
- Reproduction steps, expected/observed behavior, and whether this is source inspection, host test, compile, readback or real hardware.
- A short sanitized log excerpt and relevant UI observations; keep a private original for your own recovery.
- Record host OS/CPU, bridge/Elgato versions, Mini/MK.2 model and which pairing/connection fails.

Remove passwords, setup keys, pairing codes/tokens, network addresses/hostnames, personal paths and device identifiers. Never attach raw flash/NVS/SD/store backups, FM1 images or private package archives. Do not erase settings, format storage, flash a factory bundle or update the connected FM1 merely to reproduce a report.

A successful build/readback does not establish peripheral behavior. Public source availability is separate from binary-release clearance. Retain source and third-party license/notices. Prepare upstream proposals separately; do not submit an upstream PR or contact maintainers on this port's behalf before maintainer review.

See [contribution guidance](CONTRIBUTING_FREENOVE.md).
