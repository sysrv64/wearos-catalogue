"""Share transforms of paired fill/edge layers without replacing their assets."""
# SPDX-License-Identifier: GPL-3.0-or-later
import xml.etree.ElementTree as ET


def optimize(root):
    active = root.find(".//Group[@name='active_pleat']")
    if active is None:
        raise ValueError("Missing active Pleat group")
    pairs = 0
    for row in active.findall(".//Group"):
        if not row.get("name", "").startswith("numeral_"):
            continue
        children = list(row)
        replacement = []
        i = 0
        while i < len(children):
            fill = children[i]
            edge = children[i + 1] if i + 1 < len(children) else None
            if edge is not None and fill.tag == edge.tag == "PartImage":
                fill_image = fill.find("Image")
                edge_image = edge.find("Image")
                if fill_image is not None and edge_image is not None and fill_image.get("resource", "").startswith("pair_") and edge_image.get("resource", "").startswith("edge_"):
                    geometry = {key: fill.get(key) for key in ("x", "y", "width", "height")}
                    if any(edge.get(key) != value for key, value in geometry.items()):
                        raise ValueError("Relief fill and edge have different bounds")
                    group = ET.Element("Group", {"name": f"relief_{i // 2:02d}", **geometry})
                    for target in ("x", "y"):
                        ft = fill.find(f"Transform[@target='{target}']")
                        et = edge.find(f"Transform[@target='{target}']")
                        if ft is None or et is None or ft.attrib != et.attrib:
                            raise ValueError("Relief fill and edge have different transforms")
                        fill.remove(ft)
                        edge.remove(et)
                        # Omit an exact integral constant; the Group already carries it.
                        if ft.get("value") != geometry[target]:
                            group.append(ft)
                    for node in (fill, edge):
                        node.set("x", "0")
                        node.set("y", "0")
                        group.append(node)
                    replacement.append(group)
                    i += 2
                    pairs += 1
                    continue
            replacement.append(fill)
            i += 1
        row[:] = replacement
    if pairs != (24 + 60) * 16:
        raise ValueError(f"Unexpected relief pair count {pairs}")
