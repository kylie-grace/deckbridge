#!/usr/bin/env python3
"""Extract unchanged arm64 dylibs from the verified official v0.24.2 archive.

This reads data only. It does not execute, relink, re-sign or patch Mach-O files.
The txiki slim-v26.11.0-1 standalone format is documented in
src/js/run-main/index.js: a 12-byte trailer locates deflated QuickJS bytecode.
QuickJS serializes these latin1 literals as length-prefixed byte strings.
"""

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path
from zipfile import ZipFile

ARCHIVE_SHA = "815537a2a96f2369d871db351444474576417ba14bd0e5ace36f65af6f98a1c8"
EXPECTED = {
    "libdeckbridge_native.dylib": "1339f6917d38f6acc7893b4cfbc0019fa26d41b2f3a4d143a6bf4afc353bcde5",
    "libhidapi.dylib": "7790ca2c8f314e7ee5874ef10a3c3d9f63d43ee30873dcc62ab54d4c03607616",
}
SOURCE = "https://github.com/lukasMega/DeckBridge/releases/tag/deckbridge-v0.24.2"


def version(n):
    return f"{n >> 16}.{(n >> 8) & 255}.{n & 255}"


def macho(data):
    """Require a complete arm64 dylib; inspect commands, symbols and OS bounds."""
    magic, cpu, _, kind, count, size, _, _ = struct.unpack_from("<8I", data)
    if magic != 0xFEEDFACF or cpu != 0x100000C or kind != 6:
        raise ValueError("not an arm64 MH_DYLIB")
    if count > 100 or size + 32 > len(data):
        raise ValueError("invalid Mach-O command bounds")
    pos, end = 32, 0
    exports, dependencies, platforms = [], [], []
    for _ in range(count):
        cmd, length = struct.unpack_from("<II", data, pos)
        if length < 8 or pos + length > 32 + size:
            raise ValueError("invalid load command")
        if cmd == 0x19:  # LC_SEGMENT_64
            offset, amount = struct.unpack_from("<QQ", data, pos + 40)
            end = max(end, offset + amount)
        elif cmd == 2:  # LC_SYMTAB, nlist_64
            sym, entries, strings, amount = struct.unpack_from("<4I", data, pos + 8)
            end = max(end, sym + entries * 16, strings + amount)
            if end > len(data):
                raise ValueError("symbol table outside file")
            for i in range(entries):
                index, typ, _, _, _ = struct.unpack_from("<IBBHQ", data, sym + i * 16)
                if typ & 1 and not typ & 0xE0 and typ & 0xE:
                    stop = data.index(0, strings + index, strings + amount)
                    exports.append(data[strings + index:stop].decode())
        elif cmd == 0x1D:  # LC_CODE_SIGNATURE, retained unchanged
            offset, amount = struct.unpack_from("<II", data, pos + 8)
            end = max(end, offset + amount)
        elif cmd == 0x32:  # LC_BUILD_VERSION
            platform, minimum, sdk, _ = struct.unpack_from("<4I", data, pos + 8)
            platforms.append({"platform": platform, "minimum": version(minimum), "sdk": version(sdk)})
        elif cmd & 0x7FFFFFFF in (0xC, 0x18, 0x1F, 0x23):
            offset = struct.unpack_from("<I", data, pos + 8)[0]
            stop = data.index(0, pos + offset, pos + length)
            dependencies.append(data[pos + offset:stop].decode())
        pos += length
    if pos != 32 + size or end != len(data):
        raise ValueError("incomplete Mach-O payload")
    if any(not p.startswith(("/System/Library/", "/usr/lib/")) for p in dependencies):
        raise ValueError("non-system dynamic dependency")
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "architecture": "arm64", "exports": sorted(exports),
            "dependencies": dependencies, "build_versions": platforms}


def extract(archive):
    archive_data = archive.read_bytes()
    if hashlib.sha256(archive_data).hexdigest() != ARCHIVE_SHA:
        raise ValueError("official archive digest mismatch")
    with ZipFile(archive) as zipped:
        names = [n for n in zipped.namelist() if n.rsplit("/", 1)[-1] == "deckbridge"]
        if len(names) != 1:
            raise ValueError("expected one DeckBridge executable")
        executable = zipped.read(names[0])
    if executable[-12:-4] != b"tx1k1.jz":
        raise ValueError("unexpected txiki trailer")
    start = struct.unpack_from("<I", executable, len(executable) - 4)[0]
    if not 0 < start < len(executable) - 12:
        raise ValueError("invalid bytecode offset")
    raw = zlib.decompress(executable[start:-12])
    found, cursor = {}, 0
    while True:
        cursor = raw.find(b"\xcf\xfa\xed\xfe", cursor)
        if cursor < 0:
            break
        for width in range(1, 6):
            prefix = raw[cursor - width:cursor]
            if len(prefix) != width or prefix[-1] & 128 or any(not b & 128 for b in prefix[:-1]):
                continue
            encoded = sum((b & 127) << (7 * i) for i, b in enumerate(prefix))
            length = encoded >> 1
            if encoded & 1 or not 4096 < length <= len(raw) - cursor:
                continue
            data = raw[cursor:cursor + length]
            try:
                metadata = macho(data)
            except (ValueError, UnicodeDecodeError, struct.error):
                continue
            sha = metadata["sha256"]
            names = [name for name, expected in EXPECTED.items() if sha == expected]
            if len(names) == 1:
                if names[0] in found:
                    raise ValueError("duplicate payload")
                found[names[0]] = (data, metadata)
        cursor += 4
    if set(found) != set(EXPECTED):
        raise ValueError("both pinned native payloads were not found")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    found = extract(args.archive)
    # Validate all existing files before any write; never silently replace them.
    for name, (data, _) in found.items():
        path = args.output / name
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f"output already contains different bytes: {name}")
    args.output.mkdir(parents=True, exist_ok=True)
    for name, (data, _) in found.items():
        (args.output / name).write_bytes(data)
    report = {"source": SOURCE, "archive_sha256": ARCHIVE_SHA, "mach_o_modified": False,
              "libraries": {name: value[1] for name, value in found.items()}}
    (args.output / "extraction.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
