#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Batch adjacent opaque static native vector shapes without changing geometry.

Every candidate has a plain, identical local PartDraw coordinate space. No
references, transforms, tint, alpha, clipping, filters, blend mode, masks,
named parts, nonopaque or nested drawing styles may be moved. Preserve primitive
order and do not cross a Group/Condition or any other sibling boundary.
"""
from __future__ import annotations

import re
from xml.etree import ElementTree as ET

BOUNDS = {"x", "y", "width", "height"}
PRIMITIVES = {"Line", "Arc", "Ellipse", "Rectangle", "RoundRectangle"}
OPAQUE_COLOR = re.compile(r"#(?:[0-9A-Fa-f]{6}|[Ff]{2}[0-9A-Fa-f]{6})")


def eligible(part: ET.Element) -> bool:
    if part.tag != "PartDraw" or set(part.attrib) != BOUNDS:
        return False
    if part.get("x") != "0" or part.get("y") != "0" or not len(part):
        return False
    if not all(re.fullmatch(r"[1-9][0-9]*", part.get(k, "")) for k in ("width", "height")):
        return False
    for shape in part:
        if shape.tag not in PRIMITIVES or {"name", "id"} & set(shape.attrib):
            return False
        if len(shape) != 1:
            return False
        style = shape[0]
        if style.tag not in ("Stroke", "Fill") or len(style):
            return False
        if OPAQUE_COLOR.fullmatch(style.get("color", "")) is None:
            return False
        if {"name", "id"} & set(style.attrib):
            return False
        if any("[" in value for node in (shape, style) for value in node.attrib.values()):
            return False
    return True


def batch_static_draws(root: ET.Element) -> int:
    removed = 0
    # A snapshot prevents traversing removed nodes while mutating siblings.
    for parent in list(root.iter()):
        if parent.tag not in ("Scene", "Group", "Complication"):
            continue
        if parent.get("renderMode", "SOURCE") != "SOURCE" or parent.get("blendMode"):
            continue
        previous = None
        for child in list(parent):
            if not eligible(child):
                previous = None
                continue
            if previous is not None and child.attrib == previous.attrib:
                # Keep existing XML formatting when operating on the
                # canonical files, including mixed generated indentation.
                previous[-1].tail = child.text
                previous.extend(list(child))
                previous.tail = child.tail
                parent.remove(child)
                removed += 1
            else:
                previous = child
    return removed
