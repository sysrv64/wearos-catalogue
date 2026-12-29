#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Opt-in native RGB accents for Pleat; authored palette IDs remain intact."""
from __future__ import annotations
from pathlib import Path
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CUSTOM = '[CONFIGURATION.palette] == "custom_accents"'
POLICY = json.loads((ROOT / "source/palette-expansion.json").read_text())
ROLES = POLICY["role_labels"]
PRESETS = [("original", "As designed", POLICY["roles"]), *POLICY["native_presets"]]
AUTHORED = POLICY["settings"][0]["options"]


def expand_authored(root, palette):
    """Generate the two legacy added palettes with their existing IDs/colors."""
    import colorsys
    import re
    if all(palette.find(f"ListOption[@id='{id}']") is not None for id, _, _ in AUTHORED):
        return
    call = r"colorRgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)"
    pattern = re.compile(r'\[CONFIGURATION\.palette\]\)?\s*==\s*"[^"]+"\s*\?\s*'+call+
        r'\s*:\s*\[CONFIGURATION\.palette\]\)?\s*==\s*"[^"]+"\s*\?\s*'+call+r'\s*:\s*'+call)
    for id, label, amount in AUTHORED:
        ET.SubElement(palette, "ListOption", id=id, displayName=f"palette_extra_palette_{id}")
    def replace(match):
        base = [int(x) for x in match.groups()[-3:]]
        h, saturation, value = colorsys.rgb_to_hsv(*(c / 255 for c in base))
        result = match.group(0)
        for id, _, amount in AUTHORED:
            rgb = base if saturation < .04 else [round(c * 255) for c in colorsys.hsv_to_rgb((h+amount/360)%1,saturation,value)]
            result = f'[CONFIGURATION.palette] == "{id}" ? colorRgb('+",".join(map(str,rgb))+") : "+result
        return result
    for transform in root.iter("Transform"):
        if transform.get("target") in {"tintColor", "color", "backgroundColor", "colors"}:
            transform.set("value", pattern.sub(replace, transform.get("value", "")))


def apply(root):
    cfg = root.find("UserConfigurations")
    palette = cfg.find("ListConfiguration[@id='palette']")
    expand_authored(root, palette)
    if palette.find("ListOption[@id='custom_accents']") is not None:
        return
    ET.SubElement(palette, "ListOption", id="custom_accents", displayName="palette_custom_accents")
    native = ET.SubElement(cfg, "ColorConfiguration", id="accent_palette",
                           displayName="accent_palette_label", defaultValue="original")
    for id, label, colors in PRESETS:
        ET.SubElement(native, "ColorOption", id=id, displayName=f"accent_palette_{id}", colors=" ".join(colors))
    count = 0
    def tint(part, role, opacity=255):
        nonlocal count
        tr = part.find("Transform[@target='tintColor']")
        if tr is None:
            raise ValueError("Expected authored color transform")
        tr.set("value", f"{CUSTOM} ? [CONFIGURATION.accent_palette.{role}] : {tr.get('value')}")
        if opacity < 255:
            # Only custom mode changes edge opacity. Authored gradients remain
            # exactly as they were; no additional masks or render layers.
            part.set("alpha", "255")
            index = list(part).index(tr) + 1
            part.insert(index, ET.Element("Transform", target="alpha", value=f"{CUSTOM} ? {opacity} : 255"))
        count += 1
    for ambient in (False, True):
        top = root.find(f".//Group[@name='{'ambient' if ambient else 'active'}_pleat']")
        rows = top.findall("Condition")
        if len(rows) != 2:
            raise ValueError("Expected distinct hour and minute rows")
        for index, decision in enumerate(rows):
            role = index + (3 if ambient else 0)
            for row in decision.findall("./Compare/Group"):
                layers = list(row)
                if ambient:
                    edges = [node for node in layers[:-1] if node.find("Image").get("resource").startswith("edge_")]
                else:
                    edges = [group.findall("PartImage")[1] for group in layers[:-1]]
                if len(edges) != 16:
                    raise ValueError("Expected 16 relief contours")
                # Depth fades progressively while keeping the furthest dark
                # contour legible; active and ambient palettes remain separate.
                for j, edge in enumerate(edges):
                    factor = (.64 if ambient else .7) * (j / 16) ** 2.1
                    tint(edge, role, round(255 * (.09 + .91 * factor)))
                tint(layers[-1], role)
        star = next(part for part in top.findall("PartImage") if part.find("Image").get("resource") == "sparkle")
        tint(star, 2, 125 if ambient else 255)
    if count != 2858:
        raise ValueError(f"Unexpected native tint count {count}")

def metadata_and_strings(face):
    meta = face / "face.json"
    d = json.loads(meta.read_text())
    settings = d["editor"]["settings"]
    colors = next(s for s in settings if s["id"] == "palette")["options"]
    for id,label,_ in AUTHORED:
        if not any(x["id"] == id for x in colors):
            colors.append({"id":id,"label":label})
    if not any(x["id"] == "custom_accents" for x in colors):
        colors.append({"id":"custom_accents", "label":"Custom accents"})
    settings[:] = [s for s in settings if s["id"] != "accent_palette"]
    settings.append({"id":"accent_palette","label":"Custom accents","type":"ColorConfiguration",
                     "default":"original","options":[{"id": id,"label": label,"colors":" ".join(colors)} for id,label,colors in PRESETS]})
    d.setdefault("palette_upgrade",{}).update({"native_control":"accent_palette","native_roles":ROLES,
        "native_role_bindings":70,"custom_mode":True,
        "artwork_mode":"Five original saved palette IDs are exact, plus five editable native RGB accents with depth-dependent relief shading."})
    meta.write_text(json.dumps(d, indent=2, ensure_ascii=False)+"\n")
    labels = {"palette_custom_accents":"Custom accents", "accent_palette_label":"Custom accents"}
    labels.update({f"accent_palette_{id}":label for id,label,colors in PRESETS})
    labels.update({f"palette_extra_palette_{id}":label for id,label,_ in AUTHORED})
    russian = {
        "palette_custom_accents":"Свои акценты", "accent_palette_label":"Свои акценты",
        "accent_palette_original":"Авторская", "accent_palette_sandstone":"Песчаник",
        "accent_palette_ice":"Иней", "accent_palette_orchid":"Орхидея",
        "accent_palette_jade":"Нефрит", "palette_extra_palette_amethyst":"Аметист",
        "palette_extra_palette_moss":"Мох",
    }
    for locale, labels in [("values",labels),("values-ru",russian)]:
        strings = face/f"res/{locale}/strings.xml"
        tree = ET.parse(strings)
        root = tree.getroot()
        for key,value in labels.items():
            el = root.find(f"string[@name='{key}']")
            if el is None:
                el = ET.SubElement(root,"string",name=key)
            el.text=value
        ET.indent(tree,space="  ")
        tree.write(strings,encoding="utf-8",xml_declaration=True)


def run(face):
    xml = face/"res/raw/watchface.xml"
    tree=ET.parse(xml)
    apply(tree.getroot())
    ET.indent(tree,space="  ")
    tree.write(xml,encoding="utf-8",xml_declaration=True)
    metadata_and_strings(face)

if __name__ == "__main__":
    run(ROOT)
