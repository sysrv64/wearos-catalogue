#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Source-only native motion and geometry regression tests, not device FPS tests."""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import subprocess
import unittest
from xml.etree import ElementTree as ET

from batch_static_draws import batch_static_draws

ROOT = Path(__file__).resolve().parents[1]
CLOCK_SWEEP_FAMILIES = ("Escapement", "Ghost-Lap", "Loupe", "Overlap", "Pli", "Sunshift", "Turnpoint")


def scene(face):
    return ET.parse(ROOT / face / "res/raw/watchface.xml").getroot()


def clamp(v, lo=0.0, hi=1.0):
    return min(hi, max(lo, v))


def smooth(v):
    v = clamp(v)
    return v * v * (3 - 2 * v)


def scalar(expr):
    # Only local checked-in expression subset for numeric host proofs.
    expr = re.sub(r"\[([A-Z0-9_]+)\]", lambda m: m.group(1), expr)
    expr = expr.replace("&&", " and ").replace("||", " or ")
    if re.search(r"[^a-zA-Z0-9_+*/<>=!().,% -]", expr):
        raise ValueError(f"Unsupported scalar expression: {expr}")
    code = compile(expr, "<source motion expression>", "eval")

    def evaluate(**data):
        return eval(code, {"__builtins__": {}},
                    dict(sin=math.sin, cos=math.cos, rad=math.radians, floor=math.floor,
                         clamp=clamp, abs=abs, round=round, **data))
    return evaluate


class StaticBatchTests(unittest.TestCase):
    def test_adjacent_static_opaque_primitives_preserve_order(self):
        root = ET.fromstring("""<Scene><Group name="dial">
           <PartDraw x="0" y="0" width="480" height="480">
             <Line startX="10" startY="20" endX="12" endY="21"><Stroke color="#FFFFFF" thickness="2"/></Line>
           </PartDraw>
           <PartDraw x="0" y="0" width="480" height="480">
             <Ellipse x="4" y="8" width="2" height="2"><Fill color="#FFABC012"/></Ellipse>
           </PartDraw>
           <PartDraw name="keep" x="0" y="0" width="480" height="480">
             <Line startX="0" startY="0" endX="4" endY="5"><Stroke color="#FFFFFF" thickness="2"/></Line>
           </PartDraw>
           <PartDraw x="0" y="0" width="480" height="480">
             <Line startX="0" startY="0" endX="4" endY="5"><Stroke color="#FFFFFF" thickness="2"/></Line>
           </PartDraw>
           <PartDraw x="0" y="0" width="480" height="480">
             <Line startX="0" startY="0" endX="4" endY="5"><Stroke color="#FFFFFF" thickness="2"/></Line>
           </PartDraw>
        </Group></Scene>""")
        def primitives(r):
            return [(x.tag, x.attrib, tuple((c.tag, c.attrib) for c in x))
                    for p in r.iter("PartDraw") for x in p]
        original = primitives(root)
        self.assertEqual(batch_static_draws(root), 2)
        self.assertEqual(primitives(root), original)
        self.assertEqual(batch_static_draws(root), 0)

    def test_reject_masks_alpha_dynamic_styles_names_and_bounds(self):
        plain = '<PartDraw x="0" y="0" width="480" height="480"><Line startX="0" startY="0" endX="1" endY="1"><Stroke color="#FFFFFF" thickness="2"/></Line></PartDraw>'
        variants = [
            plain.replace('x="0"', 'x="1"'),
            plain.replace('width="480"', 'width="200"'),
            plain.replace('<PartDraw ', '<PartDraw alpha="128" '),
            plain.replace('<PartDraw ', '<PartDraw tintColor="#FFFFFF" '),
            plain.replace('<PartDraw ', '<PartDraw blendMode="SCREEN" '),
            plain.replace('<PartDraw ', '<PartDraw renderMode="MASK" '),
            plain.replace('<PartDraw ', '<PartDraw name="referenced" '),
            plain.replace('<Line ', '<Line name="referencedShape" '),
            plain.replace('#FFFFFF', '#80FFFFFF'),
            plain.replace('#FFFFFF', '[CONFIGURATION.palette.0]'),
            plain.replace('</Line>', '<Transform target="startX" value="[SECOND]"/></Line>'),
            plain.replace('</Line>', '<Reference source="startX" name="x" defaultValue="0"/></Line>'),
        ]
        for v in variants:
            with self.subTest(v=v):
                root = ET.fromstring(f'<Scene>{plain}{v}{plain}</Scene>')
                before = ET.tostring(root)
                self.assertEqual(batch_static_draws(root), 0)
                self.assertEqual(ET.tostring(root), before)
        for mode in ('renderMode="MASK"', 'blendMode="SCREEN"'):
            root = ET.fromstring(f'<Scene><Group {mode}>{plain}{plain}</Group></Scene>')
            self.assertEqual(batch_static_draws(root), 0)

    def test_every_batched_canonical_is_idempotent(self):
        for name in CLOCK_SWEEP_FAMILIES:
            with self.subTest(name=name):
                self.assertEqual(batch_static_draws(scene(name)), 0)


class MotionTests(unittest.TestCase):
    def test_perch_minute_dispatch_is_independent_of_fractional_seconds(self):
        root = scene("Perch")
        plans = json.loads(subprocess.check_output(
            ["node", str(ROOT / "Perch/source/model.cjs")]))["plans"]
        keys = [(p.get("side"), p.get("root", 0), p.get("first", 0),
                 p.get("run", 0), p.get("tilt", 0)) for p in plans]
        groups = list(dict.fromkeys(keys))
        ids = [groups.index(key) for key in keys]
        active = root.find("./Scene/Group[@name='Interactive']")
        phase_groups = {}
        for outer in active.findall("Condition"):
            if outer.find("Expressions/Expression").get("name") != "phase":
                continue
            compare = outer.find("Compare")
            group = compare.find("Group")
            key = group.get("name").removesuffix("Phase")
            inner = group.find("Condition")
            phase_groups[key] = (outer.find("Expressions/Expression").text, inner)
        self.assertEqual(set(phase_groups), {"OldTwig", "CurrentTwig", "Rest", "Flight"})
        for key, (guard, inner) in phase_groups.items():
            predicates = inner.findall("Expressions/Expression")
            self.assertTrue(all("SECOND" not in e.text and "MILLISECOND" not in e.text for e in predicates))
            compiled = [(e.get("name"), scalar(e.text)) for e in predicates]
            branches = {b.get("expression"): b.find("Group").get("name") for b in inner.findall("Compare")}
            for m in range(720):
                current = ids[m]
                previous = ids[(m - 1) % 720]
                if key == "Rest":
                    wanted = [f"RestPlan{current}"]
                elif key == "Flight":
                    wanted = [f"FlightPlan{previous}To{current}"]
                elif key == "OldTwig":
                    wanted = [] if groups[previous][0] == 0 else [f"OldTwigPlan{previous}"]
                else:
                    wanted = [] if groups[current][0] == 0 else [f"CurrentTwigPlan{current}"]
                got = [branches[n] for n, ev in compiled if ev(HOUR_0_11=m // 60, MINUTE=m % 60)]
                self.assertEqual(got, wanted, (key, m))
            # Preserve authored phase boundaries and the exact original twig
            # growth predicate. CurrentTwig's conditional is modeled directly.
            if key == "CurrentTwig":
                self.assertIn("1.24", guard)
                self.assertIn("0.48", guard)
                self.assertIn("[SECOND_MILLISECOND]", guard)
                continue
            pred = scalar(guard)
            for ms in range(60000):
                s = ms / 1000
                if key == "OldTwig":
                    want = 1 - smooth((clamp(s / 1.24) - .09) / .36) > 0
                else:
                    want = s >= 1.24 if key == "Rest" else s < 1.24
                self.assertEqual(bool(pred(SECOND_MILLISECOND=s)), want, (key, ms))

    def test_shear_common_motion_positions_preserve_live_and_ambient_coordinates(self):
        root = scene("Shear")
        groups = [g for g in root.iter("Group") if g.get("name") in ("minute_live", "minute_previous")]
        self.assertEqual(len(groups), 3)
        for g in groups:
            x = scalar(g.find("Transform[@target='x']").get("value"))
            y = scalar(g.find("Transform[@target='y']").get("value"))
            ambient = "[SECOND_MILLISECOND]" not in g.find("Transform[@target='x']").get("value")
            previous = g.get("name") == "minute_previous"
            images = list(g.iter("PartImage"))
            self.assertIn(len(images), (60, 120))
            for im in images:
                self.assertEqual((im.get("x"), im.get("y")), ("0", "0"))
                self.assertIsNone(im.find("Transform[@target='x']"))
                self.assertIsNone(im.find("Transform[@target='y']"))
            for minute in range(60):
                for sec in (0, .001, .095, .19, .285, .379, .38, 30, 59.999):
                    q = 1 if ambient else smooth(sec / .38)
                    a = math.radians(6 * (minute - 1 + q))
                    d = 191 if ambient else 191 + 8 * q if previous else 191 - 8 * (1 - q)
                    self.assertAlmostEqual(x(MINUTE=minute, SECOND_MILLISECOND=sec), 204 + d * math.sin(a), places=8)
                    self.assertAlmostEqual(y(MINUTE=minute, SECOND_MILLISECOND=sec), 214 - d * math.cos(a), places=8)

    def test_overtone_phase_dispatch_only_uses_integer_sources(self):
        root = scene("Overtone")
        guards = {e.text for e in root.iter("Expression") if e.get("name", "").startswith("phase_")}
        self.assertGreater(len(guards), 12)
        for guard in guards:
            self.assertIn("[SECOND]", guard)
            self.assertNotIn("[SECOND_MILLISECOND]", guard)
            # For integral inequalities, fractional seconds and floor(seconds)
            # always inhabit the same cell (including both ends and wrap).
            predicate = scalar(guard)
            for second in range(60):
                expected = bool(predicate(SECOND=second))
                for frac in (0, .001, .25, .5, .999):
                    self.assertEqual(bool(predicate(SECOND=second+frac)), expected)
        self.assertTrue(any("[SECOND_MILLISECOND]" in t.get("value", "") for t in root.iter("Transform")))

    def test_crosslight_integer_dispatch_preserves_opaque_frame_weights(self):
        root = scene("Crosslight")
        index = 'round(floor((([MINUTE]%2 == 0) ? [SECOND] : (59-[SECOND]))/2))'
        guards = [e.text for e in root.iter("Expression") if index in (e.text or "")]
        self.assertEqual(len(guards), 155)
        self.assertTrue(all("SECOND_MILLISECOND" not in e for e in guards))
        opacities = [t for t in root.iter("Transform") if index in t.get("value", "")]
        self.assertEqual(len(opacities), 150)
        self.assertTrue(all(t.get("target") == "alpha" and "SECOND_MILLISECOND" in t.get("value")
                            for t in opacities))
        # Resource generation guarantees source glass strips are opaque RGB.
        # At an exact descending even-second boundary, the previous index's
        # upper frame at opacity 255 is exactly the old index's lower frame.
        def weights(i, alpha):
            return {j: v for j, v in ((i, 255-alpha), (i+1, alpha)) if v > 0}
        for reverse in (False, True):
            for ms in range(60000):
                sec = ms / 1000
                swept = 60 - sec if reverse else sec
                old_i = math.floor(swept / 2)
                new_i = math.floor((59-math.floor(sec) if reverse else math.floor(sec)) / 2)
                old_a = math.floor(255 * clamp(swept / 2 - old_i) + .5)
                new_a = math.floor(255 * clamp(swept / 2 - new_i) + .5)
                self.assertEqual(weights(old_i, old_a), weights(new_i, new_a), (reverse, ms))

    def test_lustre_native_interpolation_keeps_fan_opacity_within_byte(self):
        root = scene("Lustre")
        active = root.find("./Scene/Group[@name='activeDial']")
        fans = [g for g in active.iter("Group") if g.get("name", "").startswith("activeFan")]
        self.assertEqual(len(fans), 60)
        self.assertEqual(len(list(root.iter("Animation"))), 60)
        one_palette = {}
        for fan in fans:
            self.assertEqual(fan.get("alpha"), "0")
            t = fan.find("Transform[@target='alpha']")
            self.assertEqual(t.find("Animation").attrib, {"duration": "1", "fps": "15", "interpolation": "LINEAR"})
            self.assertNotIn("SECOND_MILLISECOND", t.get("value"))
            self.assertIn("[SECOND]+1", t.get("value"))
            match = re.fullmatch(r"activeFan0_(\d+)", fan.get("name", ""))
            if match:
                one_palette[int(match.group(1))] = scalar(t.get("value"))
        self.assertEqual(set(one_palette), set(range(12)))
        def authored(sec, fan):
            d = ((sec / 300 - fan + 18) % 12) - 6
            return 255 * smooth((d + .09) / .18) * (1 - smooth((d - .91) / .18))
        max_interp = 0.0
        max_start = 0.0
        for fan, expr in one_palette.items():
            for second in range(3600):
                got = expr(SECOND=second % 60, MINUTE=second // 60)
                nxt = authored(second + 1, fan)
                self.assertAlmostEqual(got, nxt, places=8)
                current = authored(second, fan)
                max_start = max(max_start, abs(nxt-current))
                for sub in range(1, 15):
                    phase = sub / 15
                    interp = (1 - phase) * current + phase * nxt
                    max_interp = max(max_interp, abs(interp - authored(second+phase, fan)))
        # Mathematical ideal continuous interpolation, independent of actual
        # scheduling. Initial directly evaluated target may lead by <= 1 s.
        self.assertLess(max_interp, .15)
        self.assertLess(max_start, 7.1)
        print(f"Lustre analytic fan error {max_interp:.6f}/255, initial lead <= {max_start:.6f}/255")

    def test_pleat_native_sparkle_only_and_rollover(self):
        root = scene("Pleat")
        active = root.find("./Scene/Group[@name='active_pleat']")
        sparkle = next(im for im in active.findall("PartImage") if im.find("Image").get("resource") == "sparkle")
        angle = sparkle.find("Transform[@target='angle']")
        self.assertEqual(angle.get("value"), '([CONFIGURATION.motion] == "animated" ? [SECOND] : 0) * 6')
        self.assertEqual(angle.find("Animation").attrib,
                         {"duration": "1", "fps": "15", "angleDirection": "CLOCKWISE", "interpolation": "LINEAR"})
        self.assertEqual(len(list(root.iter("Animation"))), 1)
        for sec in range(60):
            self.assertEqual((sec * 6 - ((sec - 1) % 60) * 6) % 360, 6)


if __name__ == "__main__":
    unittest.main()
