#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make generated WFF conditional scene trees conform to the native contract.

Condition Compare/Default render exactly one element tree on Wear OS:
https://developer.android.com/reference/wear-os/wff/common/condition
Use a neutral Group in the current coordinate space when a source branch has
multiple renderable siblings. No flattening, hiding, reordering, alpha changes,
or changes to a child transform, local coordinate, reference, or resource.
"""
from __future__ import annotations

import argparse
import copy
import re
import sys
import xml.etree.ElementTree as E
from pathlib import Path

BRANCHES = {"Compare", "Default"}
RENDER_TREES = {
    "Group", "PartText", "PartImage", "PartAnimatedImage", "PartDraw",
    "Condition", "AnalogClock", "DigitalClock",
}
COORDINATE_SPACES = {"WatchFace", "Group", "ComplicationSlot"}
WRAPPER_PREFIX = "NormalizedBranch_"


def safe_parse(data: bytes) -> E.Element:
    # This is a build tool. Don't let XML inputs expand external or internal DTDs.
    if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValueError("DTD/entity declarations are not valid in WFF source")
    return E.fromstring(data, parser=E.XMLParser(target=E.TreeBuilder(insert_comments=True)))


def children(node: E.Element) -> list[E.Element]:
    return [child for child in node if isinstance(child.tag, str)]


def dimensions(node: E.Element) -> tuple[str, str]:
    result = tuple(node.get(k, "") for k in ("width", "height"))
    if not all(re.fullmatch(r"[1-9][0-9]*", x) for x in result):
        raise ValueError(f"{node.tag} has no positive static coordinate envelope: {result}")
    return result


DRAW_SHAPES = {"Ellipse", "Rectangle", "RoundRectangle"}

def normalize_draw_styles(root: E.Element) -> int:
    """Split a shape with a fill and stroke into identical ordered shapes.

    Each WFF shape owns exactly one Fill or Stroke. Keep draw order and
    geometry/transforms intact; fail closed for a reference-bearing shape,
    whose duplication could change dependency semantics.
    """
    count = 0
    for parent in list(root.iter()):
        for node in list(parent):
            if node.tag not in DRAW_SHAPES:
                continue
            styles = [c for c in node if c.tag in {"Fill", "Stroke"}]
            if len(styles) <= 1:
                continue
            if len(styles) != 2 or {c.tag for c in styles} != {"Fill", "Stroke"}:
                raise ValueError("Ambiguous draw styles")
            if node.get("name") or any(c.tag == "Reference" for c in node.iter()):
                raise ValueError("Cannot duplicate named or reference-bearing shape")
            at = list(parent).index(node)
            parent.remove(node)
            for offset, style in enumerate(styles):
                clone = copy.deepcopy(node)
                for child in list(clone):
                    if child.tag in {"Fill", "Stroke"} and child.tag != style.tag:
                        clone.remove(child)
                parent.insert(at + offset, clone)
            count += 1
    return count


def normalize_tree(root: E.Element) -> int:
    """Wrap render siblings recursively, returning number inserted.

    Width/height always match the nearest WatchFace, Group or ComplicationSlot;
    Complication, Compare, Condition and Scene don't create coordinate spaces.
    The Group has no opacity, tint, scale, clip, pivot, masks or blend changes.
    """
    if root.tag != "WatchFace":
        raise ValueError("Not a WatchFace root")
    reserved = {e.get("name") for e in root.iter("Group")}
    count = normalize_draw_styles(root)
    serial = 0

    def visit(node: E.Element, extent: tuple[str, str]) -> None:
        nonlocal count, serial
        if node.tag in COORDINATE_SPACES:
            extent = dimensions(node)
        if node.tag in BRANCHES:
            render_children = children(node)
            if not render_children:
                raise ValueError(f"Empty conditional {node.tag}")
            if len(render_children) > 1:
                unknown = {e.tag for e in render_children} - RENDER_TREES
                if unknown:
                    raise ValueError(f"Unsupported conditional children: {sorted(unknown)}")
                while True:
                    serial += 1
                    name = f"{WRAPPER_PREFIX}{serial:04d}"
                    if name not in reserved:
                        reserved.add(name)
                        break
                # Keep existing whitespace and every child object (including comments).
                # Only the wrapper's local whitespace is new, not mixed-content templates.
                original = list(node)
                old_tail = original[-1].tail
                wrapper = E.Element("Group", name=name, x="0", y="0",
                                    width=extent[0], height=extent[1])
                wrapper.text = node.text
                wrapper.tail = old_tail
                for child in original:
                    node.remove(child)
                    wrapper.append(child)
                if original and node.text and not node.text.strip() and "\n" in node.text:
                    original[-1].tail = node.text
                node.append(wrapper)
                count += 1
        for child in node:
            visit(child, extent)

    visit(root, dimensions(root))
    verify_tree(root)
    return count


def verify_tree(root: E.Element) -> None:
    if root.tag != "WatchFace":
        raise ValueError("Not a WatchFace root")
    for node in root.iter():
        if node.tag in DRAW_SHAPES and len([c for c in node if c.tag in {"Fill", "Stroke"}]) != 1:
            raise ValueError(f"{node.tag} requires exactly one Fill or Stroke")
        if node.tag in BRANCHES:
            content = children(node)
            if len(content) != 1 or content[0].tag not in RENDER_TREES:
                raise ValueError(f"{node.tag} {node.get('expression', '')} requires one renderable element tree")


def normalize_bytes(data: bytes) -> tuple[bytes, int]:
    root = safe_parse(data)
    count = normalize_tree(root)
    if not count:
        return data, count  # Idempotence: don't rewrite an already conforming file.
    declaration = re.match(rb"<\?xml[^?]+\?>\r?\n?", data)
    leading = declaration.group() if declaration else b""
    trailing = b"\n" if data.endswith(b"\n") else b""
    return leading + E.tostring(root, encoding="utf-8", xml_declaration=False) + trailing, count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--check", action="store_true", help="Reject nonconforming XML without editing.")
    parser.add_argument("--stdin", action="store_true", help="Normalize XML from stdin, write stdout.")
    args = parser.parse_args()
    if args.stdin:
        if args.paths or args.check:
            parser.error("--stdin cannot be mixed with --check or paths")
        data, _ = normalize_bytes(sys.stdin.buffer.read())
        sys.stdout.buffer.write(data)
        return
    if not args.paths:
        parser.error("Select XML paths or --stdin")
    for path in args.paths:
        data = path.read_bytes()
        if args.check:
            verify_tree(safe_parse(data))
            continue
        normalized, count = normalize_bytes(data)
        if count:
            temp = path.with_name(path.name + ".normalize.tmp")
            # Refuse stale scratch files; never overwrite another process's output.
            with temp.open("xb") as f:
                f.write(normalized)
            temp.replace(path)
        print(f"{path}: {count} branches normalized")


if __name__ == "__main__":
    main()
