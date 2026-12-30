#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Structural regression guard for frequently invalidated WFF scene expressions.

The values are conservative source-tree metrics, not measured FPS, CPU, or
renderer timings. All branches are counted; reference expansion assumes no
memoization. A source clock still invalidates an expression after quantization.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
from functools import lru_cache

from normalize_wff import safe_parse

TOKEN = re.compile(r"\[([A-Za-z0-9_.-]+)\]")
HOT = frozenset({"MILLISECOND", "SECOND_MILLISECOND"})
CAP = 10**15
FIELDS = ("hot_expressions", "hot_source_reads", "worst_expanded_hot_reads", "scene_nodes", "max_expression_bytes")


def capped(value: int) -> int:
    return min(CAP, value)


def expression_counts(value: str) -> tuple[int, Counter]:
    tokens = [t.group(1) for t in TOKEN.finditer(value)]
    return sum(t in HOT for t in tokens), Counter(t[10:] for t in tokens if t.startswith("REFERENCE."))


def measure(xml: bytes) -> dict[str, int]:
    root = safe_parse(xml)
    scene = root.find("Scene")
    if scene is None:
        raise ValueError("Missing Scene")
    definitions = {}
    for owner in scene.iter():
        for ref in owner.findall("Reference"):
            name, source = ref.get("name"), ref.get("source")
            if not name or not source or name in definitions:
                raise ValueError("Invalid or duplicate Reference")
            transforms = [t for t in owner.findall("Transform") if t.get("target") == source]
            variants = [v.get("value", "") for v in owner.findall("Variant") if v.get("target") == source]
            # Sum every possible authored source value; this is intentionally
            # not a claim that all Variants are evaluated at runtime.
            definitions[name] = [t.get("value", "") for t in transforms] + variants + [owner.get(source, ""), ref.get("defaultValue", "")]
    visiting = set()

    @lru_cache(maxsize=None)
    def expanded(name: str) -> int:
        if name not in definitions:
            raise ValueError(f"Unknown Reference: {name}")
        if name in visiting or len(visiting) >= 128:
            raise ValueError("Cyclic or deeply nested Reference")
        visiting.add(name)
        try:
            return capped(sum(expand(value) for value in definitions[name]))
        finally:
            visiting.remove(name)

    def expand(value: str) -> int:
        direct, refs = expression_counts(value)
        return capped(direct + sum(mult * expanded(name) for name, mult in refs.items()))

    for name in definitions:
        expanded(name)
    direct_total = total = hot_expressions = longest = 0
    for elem in scene.iter():
        if elem.tag == "Reference":
            continue  # definitions are traversed through their consumers
        values = list(elem.attrib.values())
        if elem.tag == "Expression":
            values.append(elem.text or "")
        for value in values:
            if not TOKEN.search(value):
                continue
            direct, _ = expression_counts(value)
            direct_total = capped(direct_total + direct)
            expanded_reads = expand(value)
            if expanded_reads:
                hot_expressions += 1
                total = capped(total + expanded_reads)
            longest = max(longest, len(value.encode("utf-8")))
    return dict(zip(FIELDS, (hot_expressions, direct_total, total, sum(1 for _ in scene.iter()), longest)))


def catalogue(source: Path) -> dict[str, dict[str, int]]:
    records = json.loads((source / "catalog.json").read_text())["faces"]
    results = {}
    for item in records:
        ident = item["id"]
        path = (source / item["metadata"]).resolve()
        if not path.is_relative_to(source.resolve()) or ident in results:
            raise ValueError("Invalid catalogue path or duplicate face")
        results[ident] = measure((path.parent / "res/raw/watchface.xml").read_bytes())
    return dict(sorted(results.items()))


def check(current: dict, expected: dict) -> list[str]:
    if set(current) != set(expected):
        return [f"Motion budget face inventory differs: {sorted(set(current) ^ set(expected))}"]
    issues = []
    for ident, metrics in current.items():
        previous = expected[ident]
        if set(previous) != set(FIELDS) or any(type(v) is not int or not 0 <= v <= CAP for v in previous.values()):
            raise ValueError(f"Malformed budget: {ident}")
        for key, value in metrics.items():
            if value > previous[key]:
                issues.append(f"{ident}: {key} {value} > reviewed {previous[key]}")
    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--budget", type=Path)
    parser.add_argument("--snapshot", action="store_true", help="Print an explicit candidate baseline; never update files automatically.")
    args = parser.parse_args()
    metrics = catalogue(args.root)
    if args.snapshot:
        print(json.dumps({"schema": 1, "faces": metrics}, indent=2))
        return
    budget = json.loads((args.budget or args.root / "motion-budget.json").read_text())
    if budget.get("schema") != 1:
        raise ValueError("Unknown motion budget format")
    issues = check(metrics, budget["faces"])
    if issues:
        raise SystemExit("Motion budget exceeded; review timing and device evidence before approving a new budget:\n" + "\n".join(issues))
    print(f"{len(metrics)} faces: structural motion budgets passed (not a runtime FPS measurement).")


if __name__ == "__main__":
    main()
