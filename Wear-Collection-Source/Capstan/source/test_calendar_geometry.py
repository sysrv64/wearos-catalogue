#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exhaustively check the shipped Capstan calendar wheel in both display modes."""
import ast
from functools import cache
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

# Interpret just the arithmetic subset used by these authored reference chains.
# Reject unknown syntax instead of silently skipping a changed expression.
FUNCTIONS = {
    "sin": math.sin, "cos": math.cos, "rad": math.radians,
    "clamp": lambda value, low, high: max(low, min(high, value)),
}
OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b,
       ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b,
       ast.Mod: lambda a, b: a % b}
TOKEN = re.compile(r"\[([A-Za-z0-9_.]+)\]")


def compile_expression(expression):
    node = ast.parse(TOKEN.sub(lambda m: "VAR_" + m[1].replace(".", "_"), expression), mode="eval").body

    def compile_node(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return lambda resolve: n.value
        if isinstance(n, ast.Name) and n.id.startswith("VAR_"):
            return lambda resolve: resolve(n.id[4:])
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            child = compile_node(n.operand)
            return lambda resolve: -child(resolve)
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            left, right = compile_node(n.left), compile_node(n.right)
            op = OPS[type(n.op)]
            return lambda resolve: op(left(resolve), right(resolve))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNCTIONS and not n.keywords:
            children = tuple(map(compile_node, n.args))
            fn = FUNCTIONS[n.func.id]
            return lambda resolve: fn(*(child(resolve) for child in children))
        raise AssertionError(f"Unexpected reference syntax: {ast.dump(n)}")

    return compile_node(node)


def original_calendar(hour, minute, second, ambient):
    # Independent oracle: authored source/concept/studio.cjs transmission().
    # Its raw half-angle and signed radius intentionally stay in the same frame.
    # Active production uses integer seconds; ambient uses integer minutes.
    m = minute if ambient else minute + second / 60
    a = ((hour % 12) + m / 60) * math.tau / 12 - math.pi / 2
    b = m * math.tau / 60 - math.pi / 2
    p = (a + b) / 2
    dist = -149 * max(-1, min(1, math.cos((b - a) / 2) * 9))
    return 240 + math.cos(p) * dist, 240 + math.sin(p) * dist


def verify_calendar(path):
    root = ET.parse(path).getroot()
    refs = {}
    for line in root.iter("Line"):
        for ref in line.findall("Reference"):
            source = ref.attrib["source"]
            transform = line.find(f"Transform[@target='{source}']")
            if transform is not None:
                refs["REFERENCE_" + ref.attrib["name"]] = transform.attrib["value"]

    @cache
    def compiled_reference(name):
        return compile_expression(refs[name])

    worst = 0
    for ambient in (False, True):
        group = root.find(f".//Group[@name='{'Ambient' if ambient else 'Active'}']//Group[@name='CalendarWheel']")
        assert group is not None, "Calendar wheel absent"
        wheel_x = compile_expression(group.find("Transform[@target='x']").attrib["value"])
        wheel_y = compile_expression(group.find("Transform[@target='y']").attrib["value"])
        width, height = float(group.attrib["width"]), float(group.attrib["height"])
        # The visible wheel is translated from its own centered local bounds.
        for hour in range(24):
            for minute in range(60):
                for second in range(60):
                    values = {"HOUR_0_23": hour, "MINUTE": minute, "SECOND": second}

                    def resolve(name):
                        if name not in values:
                            values[name] = compiled_reference(name)(resolve)
                        return values[name]

                    actual = wheel_x(resolve) + width / 2, wheel_y(resolve) + height / 2
                    expected = original_calendar(hour, minute, second, ambient)
                    error = math.dist(actual, expected)
                    worst = max(worst, error)
                    assert math.isfinite(error) and error < 1e-8, (
                        f"Calendar wheel mismatch {'AMBIENT' if ambient else 'ACTIVE'} "
                        f"{hour:02d}:{minute:02d}:{second:02d}: {actual} != {expected}"
                    )
    print(f"Capstan: 172800 rendered-center checks, max error {worst:.3g}px")


def test_calendar_geometry():
    verify_calendar(Path(__file__).resolve().parents[1] / "res/raw/watchface.xml")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "res/raw/watchface.xml"
    verify_calendar(target)
