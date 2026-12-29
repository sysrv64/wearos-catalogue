#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check first-party credit and the indexed legal payload independently of assets."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = root / "Wear-Collection-Source"
legal = root / "Licenses"
owner = "kerneldroid (sysrv64)"
catalog = json.loads((source / "catalog.json").read_text())
index = json.loads((legal / "index.json").read_text())
assert catalog["author"] == owner
assert index["schema"] == 1
entries = {}
for row in index["entries"]:
    archive = (legal / row["archive"]).resolve()
    assert archive.is_relative_to(legal.resolve()) and archive.is_file(), row
    assert not archive.is_symlink(), row
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == row["sha256"], row
    assert row["path"] not in entries, row
    entries[row["path"]] = archive
for face in catalog["faces"]:
    metadata = source / face["metadata"]
    m = json.loads(metadata.read_text())
    assert m["author"] == owner and m["original_work_license"] == "GPL-3.0-or-later", metadata
    folder = metadata.parent.name
    copyright_notice = entries[f"{folder}/licenses/WATCH-FACE-LICENSE-NOTICE.txt"]
    credit = entries[f"{folder}/source/CREDITS-ORIGINAL.md"]
    assert owner in copyright_notice.read_text() and "GPL-3.0-or-later" in copyright_notice.read_text(), folder
    assert owner in credit.read_text(), folder
print(f"{len(catalog['faces'])} authored faces, {len(entries)} indexed license and credit checks passed")
