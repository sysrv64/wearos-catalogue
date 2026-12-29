#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Deterministic host tests for native conditional structure and semantics.

Optional --baseline DIR compares rev7 XMLs to corrected rev8 source while
independently erasing identity wrappers and allowing only individually reviewed repairs.
The source-only default suite requires no Android SDK, Java, network, fonts,
or generated artwork. It never writes face sources.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import unittest
import xml.etree.ElementTree as E
from pathlib import Path

from normalize_wff import BRANCHES, COORDINATE_SPACES, WRAPPER_PREFIX, children, dimensions, normalize_bytes, normalize_tree, safe_parse, verify_tree

ROOT = Path(__file__).resolve().parents[1]
PREFIX = re.compile(r"^NormalizedBranch_[0-9]{4,}$")
MIXED = {"Template", "Font", "Text", "TextCircular", "BitmapText", "BitmapFont", "Upper", "Lower"}
BOOL_OLD = "round(255*clamp(clamp([HEART_RATE],0,240)>0,0,1))"
BOOL_NEW = "round(255*clamp(((clamp([HEART_RATE],0,240)>0) ? 1 : 0),0,1))"
REPR_NAME = re.compile(r"^slot_<Element 'Compare' at 0x[0-9a-fA-F]+>(_.+)$")


def is_wrapper(node):
    return node.tag == "Group" and PREFIX.fullmatch(node.get("name", "")) is not None


def semantics(node, mixed_parent=False):
    """Independent projected tree, preserving order, attributes, and mixed text.

    Identity wrappers are removed only where they were introduced directly by
    a branch; all original nested groups are retained. Layout-only whitespace
    in structural nodes is immaterial. Within text/template nodes it is exact.
    """
    mixed = mixed_parent or node.tag in MIXED
    nested = []
    for c in node:
        if node.tag in BRANCHES and is_wrapper(c):
            # Wrapper's own tail is layout whitespace. Internal authored text
            # and element structure are still compared recursively.
            nested.extend(semantics(g, mixed) for g in c)
        else:
            nested.append(semantics(c, mixed))
    tail = node.tail or ""
    text = node.text or ""
    return (node.tag, tuple(sorted(node.attrib.items())),
            text if mixed or text.strip() else "", tail if mixed_parent or tail.strip() else "", tuple(nested))


def check_neutral_wrappers(node, extent=None, parent=None):
    """Assert the wrapper really is coordinate-transparent, not simply named so."""
    if is_wrapper(node):
        assert parent is not None and parent.tag in BRANCHES
        assert len(children(parent)) == 1
        assert set(node.attrib) == {"name", "x", "y", "width", "height"}
        assert node.get("x") == node.get("y") == "0"
        assert dimensions(node) == extent
        assert len(children(node)) >= 2
    if node.tag in COORDINATE_SPACES:
        extent = dimensions(node)
    return int(is_wrapper(node)) + sum(check_neutral_wrappers(child, extent, node) for child in node)


def source_faces():
    catalogue = json.loads((ROOT / "catalog.json").read_text())
    for entry in catalogue["faces"]:
        path = ROOT / entry["metadata"]
        yield path.parent.name, path.parent / "res/raw/watchface.xml"


def original_allowed_repairs(name, root):
    """Edit the comparison baseline only, through individually named repairs."""
    if name == "Loupe":
        matches = [t for t in root.iter("Transform") if t.get("value") == BOOL_OLD]
        assert len(matches) == 8 and all(t.get("target") == "alpha" for t in matches)
        for t in matches:
            t.set("value", BOOL_NEW)
    if name == "Crosslight":
        c = root.find('./UserConfigurations/ColorConfiguration[@id="palette"]')
        assert c is not None
        c.tag = "ListConfiguration"
        for option in c:
            assert option.tag == "ColorOption"
            option.tag = "ListOption"
            del option.attrib["colors"]
    if name == "Detent":
        palette = root.find('./UserConfigurations/ListConfiguration[@id="palette"]')
        for i, option in enumerate(palette):
            old_icon = "preview" if i == 0 else f"preview_{i}"
            assert option.get("icon") == old_icon
            option.set("icon", "editor_palette_" + option.get("id"))
    if name in {"Mitosis", "Peek", "Vernier"}:
        matched = 0
        for slot in root.iter("ComplicationSlot"):
            for g in slot.iter("Group"):
                m = REPR_NAME.fullmatch(g.get("name", ""))
                if m:
                    g.set("name", "slot_" + slot.get("slotId") + m[1])
                    matched += 1
        assert matched == 46


class TestNormalization(unittest.TestCase):
    def test_split_fill_stroke_without_geometry_change(self):
        data = b'<WatchFace width="480" height="480"><Scene><PartDraw x="0" y="0" width="100" height="100"><RoundRectangle x="1" y="2" width="98" height="96" cornerRadiusX="12" cornerRadiusY="12"><Fill color="#FFFFFF"/><Stroke color="#000000" thickness="2"/><Transform target="x" value="[MINUTE]"/></RoundRectangle></PartDraw></Scene></WatchFace>'
        root = safe_parse(data)
        self.assertEqual(normalize_tree(root), 1)
        shapes = root.findall(".//RoundRectangle")
        self.assertEqual(len(shapes), 2)
        self.assertEqual(shapes[0].attrib, shapes[1].attrib)
        self.assertEqual([s[0].tag for s in shapes], ["Fill", "Stroke"])
        self.assertEqual(shapes[0].find("Transform").attrib, shapes[1].find("Transform").attrib)
        self.assertEqual(normalize_tree(root), 0)
        verify_tree(root)

    def test_nested_coordinate_spaces(self):
        xml = b"""<WatchFace width="320" height="420"><Scene>
        <Group x="15" y="12" width="125" height="88" name="panel" scaleX="2">
        <Condition><Expressions><Expression name="a">1</Expression></Expressions>
        <Compare expression="a"><PartText x="-3" y="8" width="30" height="18"/>
        <Condition><Expressions><Expression name="b">0</Expression></Expressions><Compare expression="b"><PartImage x="0" y="0" width="12" height="12"/></Compare>
        <Default><PartDraw x="11" y="13" width="4" height="4"/>
        <PartDraw x="4" y="7" width="41" height="42"/></Default>
        </Condition></Compare></Condition></Group>
        <ComplicationSlot width="91" height="37" x="100" y="0"><Complication type="SHORT_TEXT">
        <Condition><Expressions><Expression name="t">1</Expression></Expressions>
        <Compare expression="t"><PartImage x="11" y="4" width="20" height="20"/>
        <PartText x="32" y="0" width="50" height="37"/></Compare></Condition></Complication></ComplicationSlot>
        </Scene></WatchFace>"""
        before = safe_parse(xml)
        after_bytes, count = normalize_bytes(xml)
        after = safe_parse(after_bytes)
        self.assertEqual(count, 3)
        self.assertEqual(semantics(before), semantics(after))
        self.assertEqual(check_neutral_wrappers(after), 3)
        self.assertEqual(normalize_bytes(after_bytes), (after_bytes, 0))

    def test_preserves_order_masks_references_and_template_text(self):
        xml = b"""<WatchFace width="480" height="480"><Scene>
        <Condition><Expressions><Expression name="a">1</Expression></Expressions>
        <Compare expression="a"><PartDraw x="0" y="0" width="480" height="480" blendMode="SCREEN">
        <Rectangle x="0" y="0" width="10" height="10"><Fill color="#FFFFFF"/></Rectangle>
        <Transform target="alpha" value="32"/><Reference name="originalRef" source="alpha" defaultValue="0"/>
        </PartDraw><PartImage x="-13" y="-3" width="20" height="20" renderMode="MASK"><Image resource="same_resource"/></PartImage>
        <PartText x="0" y="0" width="10" height="20"><Text><Font family="SYNC_TO_DEVICE" size="12">
        <Template>%s : %s<Parameter expression="[MINUTE]"/><Parameter expression="[SECOND]"/></Template>
        </Font></Text></PartText></Compare>
        </Condition></Scene></WatchFace>"""
        before = safe_parse(xml)
        after_bytes, count = normalize_bytes(xml)
        after = safe_parse(after_bytes)
        self.assertEqual(count, 1)
        self.assertEqual(semantics(before), semantics(after))
        self.assertEqual(check_neutral_wrappers(after), 1)
        self.assertEqual(list(after.iter("Template"))[0].text, "%s : %s")

    def test_single_child_already_valid_and_does_not_rewrite(self):
        xml = b'<?xml version="1.0" encoding="utf-8"?>\n<WatchFace width="10" height="20"><Scene><Condition><Compare expression="a"><Group name="a" x="0" y="0" width="10" height="20" /></Compare></Condition></Scene></WatchFace>\n'
        self.assertEqual(normalize_bytes(xml), (xml, 0))

    def test_typed_fail_closed_inputs(self):
        for content in ("<Compare/>", "<Compare><Transform/></Compare>", "<Compare><Transform/><PartDraw/></Compare>"):
            xml = f'<WatchFace width="10" height="20"><Scene><Condition>{content}</Condition></Scene></WatchFace>'.encode()
            with self.assertRaises(ValueError):
                normalize_bytes(xml)
        with self.assertRaises(ValueError):
            normalize_bytes(b'<!DOCTYPE WatchFace [<!ENTITY a "no">]><WatchFace width="20" height="20"/>')
        with self.assertRaises(ValueError):
            normalize_bytes(b'<WatchFace width="0" height="20"/>')

    def test_name_collision_is_deterministic(self):
        xml = b'<WatchFace width="10" height="20"><Scene><Group name="NormalizedBranch_0001" x="0" y="0" width="10" height="20"/><Condition><Compare><PartText/><PartDraw/></Compare></Condition></Scene></WatchFace>'
        after, count = normalize_bytes(xml)
        self.assertEqual(count, 1)
        self.assertIn(b'name="NormalizedBranch_0002"', after)

    def test_all_source_faces_and_profile_sources(self):
        names = []
        for name, p in source_faces():
            with self.subTest(face=name):
                names.append(name)
                data = p.read_bytes()
                root = safe_parse(data)
                verify_tree(root)
                self.assertEqual(normalize_bytes(data), (data, 0))
                check_neutral_wrappers(root)
                # A multi-role ColorConfiguration must use role-indexed values,
                # not a string option ID compared against an RGB value.
                for config in root.findall("./UserConfigurations/ColorConfiguration"):
                    opts = list(config)
                    if len(opts[0].get("colors", "").split()) > 1:
                        self.assertNotIn(f"[CONFIGURATION.{config.get('id')}]", data.decode())
                profile = p.parents[2] / "compatibility/fastwwf-profile.tsv"
                if profile.exists():
                    lines = profile.read_text().splitlines()
                    self.assertEqual(lines[0].split("\t")[2], hashlib.sha256(data).hexdigest())
                    for line in lines[1:]:
                        fields = line.split("\t")
                        if fields[0] == "R":
                            refs = [r for r in root.iter("Reference") if r.get("name") == fields[1]]
                            self.assertEqual(len(refs), 1)
                            owner = next(e for e in root.iter() if refs[0] in list(e))
                            transforms = [t for t in owner.findall("Transform") if t.get("target") == refs[0].get("source")]
                            self.assertEqual(len(transforms), 1)
                            self.assertEqual(hashlib.sha256(transforms[0].get("value").encode()).hexdigest(), fields[2])
                        if fields[0] == "X":
                            payload = base64.b64decode(fields[2], validate=True)
                            self.assertEqual(hashlib.sha256(payload).hexdigest(), fields[1])
                            verify_tree(safe_parse(payload))
                            check_neutral_wrappers(safe_parse(payload))
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 29)

    def test_detent_dedicated_lightweight_editor_icons(self):
        d = ROOT / "Detent"
        r = safe_parse((d / "res/raw/watchface.xml").read_bytes())
        palette = r.find('./UserConfigurations/ListConfiguration[@id="palette"]')
        assets = {Path(e["path"]).stem:e for e in json.loads((d/"generated-assets.json").read_text())["files"]}
        self.assertEqual((assets["preview"]["width"], assets["preview"]["height"]), (480,480))
        self.assertNotIn("preview_1", assets)
        self.assertNotIn("preview_2", assets)
        icons = [o.get("icon") for o in palette]
        self.assertEqual(icons[:3], ["editor_palette_carbon", "editor_palette_atlantic", "editor_palette_moss"])
        icons = [x for x in icons if x is not None]
        self.assertTrue(all(x in assets for x in icons))
        self.assertEqual(len({assets[x]["rgba_sha256"] for x in icons}), len(icons))
        self.assertTrue(all((assets[x]["width"], assets[x]["height"]) == (192,192) for x in icons))

    def test_specific_live_palette_and_loupe_regressions(self):
        c = safe_parse((ROOT / "Crosslight/res/raw/watchface.xml").read_bytes())
        palette = c.find('./UserConfigurations/ListConfiguration[@id="palette"]')
        self.assertEqual([e.get("id") for e in palette][:3], ["prism", "ember", "glacier"])
        self.assertEqual(palette.get("defaultValue"), "prism")
        e = safe_parse((ROOT / "Loupe/res/raw/watchface.xml").read_bytes())
        self.assertGreaterEqual(sum(t.get("value") == BOOL_NEW and t.get("target") == "alpha" for t in e.iter("Transform")), 8)
        self.assertFalse(any(t.get("value") == BOOL_OLD for t in e.iter("Transform")))
        # Native numerical equivalent of the approved availability condition.
        for heart_rate in (-240, -1, 0, .01, 40, 72, 120, 240, 301):
            hr = min(240, max(0, heart_rate))
            self.assertEqual(round(255 * min(1, max(0, 1 if hr > 0 else 0))), 255 if heart_rate > 0 else 0)
        for name in ("Mitosis", "Peek", "Vernier"):
            r = safe_parse((ROOT / name / "res/raw/watchface.xml").read_bytes())
            for slot in r.iter("ComplicationSlot"):
                names = [g.get("name", "") for g in slot.iter("Group") if g.get("name", "").startswith("slot_")]
                self.assertEqual(len(names), len(set(names)))
                self.assertTrue(all(n.startswith("slot_" + slot.get("slotId") + "_") for n in names))
                self.assertFalse(any(REPR_NAME.fullmatch(n) for n in names))


def baseline_audit(directory: Path):
    count = 0
    faces = 0
    for name, p in source_faces():
        old_path = directory / name / "watchface.xml"
        if not old_path.is_file():
            old_path = directory / name / "res/raw/watchface.xml"
        if not old_path.is_file():
            continue
        before = safe_parse(old_path.read_bytes())
        original_allowed_repairs(name, before)
        after = safe_parse(p.read_bytes())
        wraps = check_neutral_wrappers(after)
        if semantics(before) != semantics(after):
            raise AssertionError(f"{name}: ordered render tree, geometry, attrs or text differ beyond reviewed repairs")
        faces += 1
        count += wraps
    if faces != 19 or count != 1490:
        raise AssertionError(f"Expected exact rev7 repair baseline 19/1490, got {faces}/{count}")
    print(f"Baseline structural equivalence: {faces} faces, {count} coordinate-neutral wrappers; all original tree elements, order, geometry, transforms, references, resource IDs and mixed text retained except individually tested repairs.", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", type=Path)
    args, rest = p.parse_known_args()
    if args.baseline:
        baseline_audit(args.baseline)
    unittest.main(argv=[__file__, *rest])
