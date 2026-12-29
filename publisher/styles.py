#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate and encode editorial style chips from an authoring catalogue.

The WHC1 signature binds styles.tsv exactly like faces.tsv, and the result is
safe to read by old and new managers. A catalogue without style metadata is a
legacy catalogue; its faces remain available under the neutral All filter.
"""
import base64
import re
import unicodedata

STYLE_ID = re.compile(r"[a-z][a-z0-9-]{0,31}\Z")
FACE_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
LOCALES = ("en", "ru", "zh")


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _label(value, max_length=64):
    _check(
        isinstance(value, str)
        and 1 <= len(value) <= max_length
        and value == value.strip()
        and all(unicodedata.category(c) not in {"Cc", "Cf", "Cs"} for c in value),
        "Invalid catalogue style label",
    )
    return base64.urlsafe_b64encode(value.encode("utf-8")).decode("ascii").rstrip("=")


def style_metadata(catalogue, signed_face_ids):
    groups = catalogue.get("style_groups", [])
    faces = catalogue["faces"]
    _check(isinstance(groups, list) and len(groups) <= 32, "Too many catalogue style groups")
    _check(isinstance(faces, list) and len(faces) <= 256, "Too many catalogue faces")
    bindings = {}
    for group in groups:
        _check(
            isinstance(group, dict) and set(group) == {"id", "labels"},
            "Malformed catalogue style group",
        )
        ident = group["id"]
        labels = group["labels"]
        _check(
            isinstance(ident, str)
            and STYLE_ID.fullmatch(ident)
            and ident != "all"
            and ident not in bindings,
            "Invalid or duplicate catalogue style ID",
        )
        _check(isinstance(labels, dict) and set(labels) == set(LOCALES), "Invalid style locales")
        bindings[ident] = (tuple(_label(labels[locale]) for locale in LOCALES), [])
    ids = set()
    for face in faces:
        ident = face["id"]
        _check(
            isinstance(ident, str)
            and len(ident) <= 80
            and FACE_ID.fullmatch(ident)
            and ident not in ids,
            "Invalid or duplicate catalogue face ID",
        )
        ids.add(ident)
        tags = face.get("styles", [])
        _check(
            isinstance(tags, list)
            and len(tags) <= 32
            and all(isinstance(tag, str) and tag in bindings for tag in tags)
            and len(tags) == len(set(tags)),
            "Unknown or duplicate style for face " + ident,
        )
        for tag in tags:
            bindings[tag][1].append(ident)
    _check(ids == set(signed_face_ids), "Styles and signed catalogue face IDs differ")
    # Empty groups disappear automatically when a test catalogue is scoped to
    # fewer faces or when an editorial group has no current members.
    rows = ["WHS1"]
    for ident, (labels, members) in bindings.items():
        if members:
            rows.append("\t".join((ident, *labels, ",".join(sorted(members)))))
    return ("\n".join(rows) + "\n").encode("utf-8")

def description_metadata(faces_by_id):
    """Existing face.json short English summaries, signed independently."""
    _check(isinstance(faces_by_id, dict) and 1 <= len(faces_by_id) <= 256, "Invalid description count")
    rows = ["WHD1"]
    for ident, summary in sorted(faces_by_id.items()):
        _check(isinstance(ident, str) and FACE_ID.fullmatch(ident), "Invalid description identity")
        rows.append(ident + "\t" + _label(summary, 160))
    return ("\n".join(rows) + "\n").encode("utf-8")
