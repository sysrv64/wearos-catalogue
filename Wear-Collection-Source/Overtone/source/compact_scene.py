#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Factor Overtone's interpolated wave pose banks, preserving RGBA layer order.

The original bank has four overlapping neighboring samples per battery/phase
cell. A sample recurs in four adjacent cells with identical geometry and image.
Keep each sample once, gate its visibility to those cells and select its exact
old opacity expression. The phase-zero sample requires two ordered occurrences
for normal and wraparound intervals. No asset, color filter, pose geometry,
animation, clock, fallback, provider or AOD changes.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
import copy
from pathlib import Path
import re
import xml.etree.ElementTree as ET


def expressions(condition):
    return {e.get("name"): e.text.strip() for e in condition.find("Expressions")}


def gate(parent, name, expression, child):
    condition = ET.SubElement(parent, "Condition")
    ET.SubElement(ET.SubElement(condition, "Expressions"), "Expression", name=name).text = expression
    ET.SubElement(condition, "Compare", expression=name).append(child)


def node_signature(node):
    """Compare parsed geometry/filter trees, independent of indentation or name."""
    return (node.tag, {k: v for k, v in node.attrib.items() if k != "name"},
            (node.text or "").strip(), tuple(node_signature(c) for c in node))


def compact_bank(bank):
    battery = expressions(bank)
    samples = defaultdict(list)
    for b_branch in bank.findall("Compare"):
        b = int(b_branch.get("expression")[1:])
        phase_bank = b_branch.find("Condition")
        if phase_bank is None:
            phase_bank = b_branch.find("Group/Condition")
        phase = expressions(phase_bank)
        for p_branch in phase_bank.findall("Compare"):
            p = int(p_branch.get("expression")[1:])
            rasters = list(p_branch.iter("PartImage"))
            assert len(rasters) == 4
            groups = [g for g in p_branch.iter("Group") if (g.get("name") or "").startswith("Pose raster ")]
            assert len(groups) == 4
            for group, image in zip(groups, rasters):
                match = re.fullmatch(r"wave_(\d+)_(\d+)_(\d+)", image.find("Image").get("resource"))
                theme, bi, pi = map(int, match.groups())
                key = (bi, pi if pi or p == 0 else max(int(k[1:]) for k in phase)+1)
                pose = copy.deepcopy(group)
                img = pose.find("PartImage")
                opacity = img.find("./Transform[@target='alpha']")
                alpha = opacity.get("value") if opacity is not None else "255"
                if opacity is not None:
                    img.remove(opacity)
                samples[key].append((b, p, battery[b_branch.get("expression")], phase[p_branch.get("expression")], alpha, pose))
    assert len(samples) == 143 and sum(map(len, samples.values())) == 480
    result = ET.Element("Group", name="CompactedPoseBank", x="0", y="0", width="480", height="480")
    # ascending battery then phase exactly matches the old source-over render
    # ordering; the phase 0 wrap duplicate is sorted after phase 11.
    for bi in sorted({k[0] for k in samples}):
        rows = [(key, samples[key]) for key in sorted(samples) if key[0] == bi]
        battery_terms = sorted({entry[2] for _, entries in rows for entry in entries})
        row = ET.Element("Group", name=f"PoseBattery_{bi}", x="0",y="0",width="480",height="480")
        gate(result, f"battery_{bi}", " || ".join(f"({s})" for s in battery_terms), row)
        for (bi, pi), entries in rows:
            pose = entries[0][-1]
            assert all(node_signature(e[-1]) == node_signature(pose) for e in entries)
            pose.set("name", f"Pose raster compact {bi}-{pi}")
            # Each original cell contributes an unchanged exact opacity expression
            # and the original cell's battery/phase domain. No rounded surrogate.
            # Both gates already hold. The inner branches can use the final
            # member as a fallback; this avoids re-evaluating redundant cell
            # predicates while retaining the exact old opacity values.
            by_battery = defaultdict(list)
            for entry in entries:
                by_battery[entry[2]].append((entry[3], entry[4]))

            def select(options):
                result = options[-1][1]
                for predicate, value in reversed(options[:-1]):
                    result = f"({predicate}) ? ({value}) : ({result})"
                return result

            alpha = select([(battery_term, select(phase_options))
                            for battery_term, phase_options in by_battery.items()])
            ET.SubElement(pose.find("PartImage"), "Transform", target="alpha", value=alpha)
            gate(row, f"phase_{pi}", " || ".join(f"({s})" for s in sorted({e[3] for e in entries})), pose)
    return result


def compact(root):
    # The bank is recognizable by its 10 battery intervals and 480 authored
    # wave layers. Refuse any future shape that doesn't meet this contract.
    count = 0
    for parent in list(root.iter()):
        for index, child in enumerate(list(parent)):
            if child.tag != "Condition":
                continue
            ex = child.find("Expressions")
            if ex is None or [e.get("name") for e in ex] != [f"b{i}" for i in range(10)]:
                continue
            wave_count = sum(i.get("resource","").startswith("wave_") for i in child.iter("Image"))
            if wave_count != 480:
                continue
            result = compact_bank(child)
            # Preserve unique identifier scope across palette banks.
            suffix = str(count)
            for group in result.iter("Group"):
                group.set("name",f"{group.get('name')}_{suffix}")
            parent.remove(child)
            parent.insert(index, result)
            count += 1
    if count not in (0, 3, 5):
        raise ValueError(f"Unexpected Overtone palette bank count: {count}")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path)
    args = parser.parse_args()
    tree = ET.parse(args.xml)
    count = compact(tree.getroot())
    if count:
        ET.indent(tree, "  ")
        tree.write(args.xml, encoding="utf-8", xml_declaration=True)
    print(f"Compacted {count} Overtone pose banks")


if __name__ == "__main__":
    main()
