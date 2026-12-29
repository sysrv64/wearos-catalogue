# SPDX-License-Identifier: GPL-3.0-or-later
"""Move variant choice below common depth geometry and color.

Every group contains one visible numeral mask. This removes repeated tint and
position calculations without introducing fake reference carriers or textures.
"""
import copy
import xml.etree.ElementTree as ET


def layers(row, mode):
    if mode == "active":
        result = [(pair.findall("PartImage"), pair) for pair in list(row)[:-1]]
    else:
        result = [(list(row)[2*i:2*i + 2], row[2*i]) for i in range(16)]
    return result + [([row[-1]], row[-1])]


def transforms(part):
    return [transform.attrib for transform in part.findall("Transform")]


def share(root):
    for mode in ("active", "ambient"):
        group = root.find(f".//Group[@name='{mode}_pleat']")
        for side, condition in enumerate(group.findall("Condition")):
            variants = condition.findall("Compare")
            rows = [branch.find("Group") for branch in variants]
            depth_rows = [layers(row, mode) for row in rows]
            new_row = ET.Element(
                "Group", name=f"relief_row_{side}", x="0", y="0",
                width="480", height="480",
            )
            for depth, (parts, placement) in enumerate(depth_rows[0]):
                bounds = {
                    attr: placement.get(attr)
                    for attr in ("x", "y", "width", "height")
                }
                common = ET.SubElement(
                    new_row, "Group", name=f"relief_depth_{depth:02d}", **bounds,
                )
                for transform in placement.findall("Transform"):
                    if transform.get("target") in ("x", "y"):
                        common.append(copy.deepcopy(transform))
                for kind, part in enumerate(parts):
                    attributes = {
                        attr: part.get(attr) for attr in ("width", "height")
                    }
                    for key in ("tintColor", "alpha"):
                        if part.get(key) is not None:
                            attributes[key] = part.get(key)
                    holder = ET.SubElement(
                        common, "Group", name=f"layer_{kind}", x="0", y="0",
                        **attributes,
                    )
                    for transform in part.findall("Transform"):
                        if transform.get("target") not in ("x", "y"):
                            holder.append(copy.deepcopy(transform))
                    selection = ET.SubElement(holder, "Condition")
                    selection.append(copy.deepcopy(condition.find("Expressions")))
                    for branch, row_layers in zip(variants, depth_rows):
                        actual, position = row_layers[depth]
                        candidate = actual[kind]
                        # Only the selected resource may differ. Fail closed
                        # on any newly authored geometry or transform.
                        if (
                            position.attrib != placement.attrib
                            or transforms(position) != transforms(placement)
                            or candidate.attrib != part.attrib
                            or transforms(candidate) != transforms(part)
                        ):
                            raise ValueError(
                                f"Different geometry or color at {mode}/{side}/{depth}/{kind}"
                            )
                        comparison = ET.SubElement(
                            selection, "Compare", expression=branch.get("expression"),
                        )
                        image = ET.SubElement(
                            comparison, "PartImage", x="0", y="0",
                            width=part.get("width"), height=part.get("height"),
                        )
                        image.append(copy.deepcopy(candidate.find("Image")))
            index = list(group).index(condition)
            group.remove(condition)
            group.insert(index, new_row)
