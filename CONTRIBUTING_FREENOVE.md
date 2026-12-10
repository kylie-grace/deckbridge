# Contributing: DeckBridge macOS package source Freenove integration

[Maintained repository](https://github.com/kylie-grace/deckbridge) · [Platform handbook](https://github.com/kylie-grace/freenove-app-deck)

Start with [the component guide](FREENOVE_PLATFORM.md), [support requirements](SUPPORT_FREENOVE.md) and the preserved upstream README. Private-workstation references in historical docs describe provenance; contributors should use their own explicit tool/cache/temp paths.

- Keep upstream history/authorship and the original board path. Separate generic fixes, board support and optional Launcher policy.
- Preserve exact SDK/library pins until an intentional, tested dependency change. Do not mix DeckBridge native/JS ABIs or bypass preflight.
- For firmware, build a measured ESP32-S3 raw app. Keep bootloader/table/NVS/other-app/store ownership with the managed installer.
- Include useful component-local tests and exact commands/results. Separate host checks, compilation, image verification and physical qualification; keep unavailable tests incomplete.
- Supply sanitized fixtures/logs only. Do not commit credentials, pairing state, backups, private archives or unresolved external loader/FM1 blobs.

Source here retains `MIT`; preserve the original MIT/GPL/LGPL terms as applicable, plus all NOTICE/LICENSING/third_party and asset terms. A root license does not relicense dependencies or clear a public binary.

Request review in this maintained fork for its changes. Upstream authors must not be presented as supporting this port. Prepare reusable upstream changes separately and obtain maintainer review before submitting an upstream PR or contact on this port's behalf. This guide creates no PR, issue, release or message.
