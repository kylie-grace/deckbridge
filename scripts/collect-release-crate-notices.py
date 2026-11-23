#!/usr/bin/env python3
"""Collect license files from checksum-verified Cargo archives, not edited caches."""
import argparse
import hashlib
import json
import re
import tarfile
import tomllib
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--tree", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    wanted = set(re.findall(r"^(\S+) v(\S+)", args.tree.read_text(encoding="utf-8-sig"), re.M))
    packages = tomllib.loads(args.lock.read_text(encoding="utf-8"))["package"]
    report = []
    args.output.mkdir(parents=True, exist_ok=True)
    for item in packages:
        if (item["name"], item["version"]) not in wanted or "checksum" not in item:
            continue
        ident = f"{item['name']}-{item['version']}"
        archive = args.cache / f"{ident}.crate"
        raw = archive.read_bytes()
        if hashlib.sha256(raw).hexdigest() != item["checksum"]:
            raise ValueError(f"Cargo archive checksum mismatch: {ident}")
        copied = []
        with tarfile.open(archive, "r:gz") as source:
            for member in source.getmembers():
                if not member.isfile():
                    continue
                relative = member.name.removeprefix(ident + "/")
                if relative.startswith("/") or ".." in Path(relative).parts:
                    raise ValueError("unexpected archive path")
                name = Path(relative).name.upper()
                if re.match(r"^(LICENSE|LICENCE|COPYING|COPYRIGHT|NOTICE)([.-]|$)", name):
                    data = source.extractfile(member).read()
                    destination = args.output / "cargo" / ident / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(data)
                    copied.append(relative)
                if item["name"] == "jpeg-encoder" and relative == "src/fdct.rs":
                    data = source.extractfile(member).read()
                    marker = b" * This file contains a slower"
                    if not data.startswith(b"/*") or marker not in data:
                        raise ValueError("expected complete IJG terms in pinned fdct header")
                    # Retain the original attribution and all terms, not a cache-local
                    # Chromium note. This is documentation, not copied implementation.
                    header = data[:data.index(marker)] + b" */\n"
                    target = args.output / "cargo" / ident / "IJG-FDCT-NOTICE.txt"
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(header)
                    copied.append("IJG-FDCT-NOTICE.txt (from original src/fdct.rs)")
            if not copied:
                raise ValueError(f"No license notice found for {ident}")
        report.append({"package": ident, "archive_sha256": item["checksum"],
                       "source": f"https://static.crates.io/crates/{item['name']}/{ident}.crate",
                       "notices": sorted(copied)})
    if not any(x["package"] == "jpeg-encoder-0.7.1" for x in report):
        raise ValueError("expected jpeg-encoder IJG notice missing")
    (args.output / "cargo-provenance.json").write_text(
        json.dumps({"public_distribution_audit_complete": False, "packages": report}, indent=2) + "\n",
        encoding="utf-8")
    print(f"Verified Cargo license archives: {len(report)}")


if __name__ == "__main__":
    main()
