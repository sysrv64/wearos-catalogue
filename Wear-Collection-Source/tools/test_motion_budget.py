#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
import unittest
from motion_budget import check, measure


def xml(inner):
    return f"<WatchFace width='10' height='10'><Scene>{inner}</Scene></WatchFace>".encode()


class MotionBudgetTest(unittest.TestCase):
    def test_quantization_does_not_remove_source(self):
        out = measure(xml("<Group><Transform target='angle' value='floor([MILLISECOND]/60)'/></Group>"))
        self.assertEqual(out["hot_expressions"], 1)
        self.assertEqual(out["hot_source_reads"], 1)

    def test_native_seconds_animation_is_not_a_millisecond_expression(self):
        out = measure(xml("<Group><Transform target='angle' value='[SECOND]*6'><Animation duration='1'/></Transform></Group>"))
        self.assertEqual(out["hot_expressions"], 0)

    def test_reference_diamond_counts_expansion(self):
        out = measure(xml("""
          <Group><Transform target='x' value='[MILLISECOND]'/><Reference name='t' source='x' defaultValue='0'/></Group>
          <Group><Transform target='x' value='[REFERENCE.t]+[REFERENCE.t]'/><Reference name='s' source='x' defaultValue='0'/></Group>
          <Group><Transform target='angle' value='[REFERENCE.s]+[REFERENCE.s]'/></Group>
        """))
        self.assertEqual(out["hot_source_reads"], 1)
        self.assertEqual(out["hot_expressions"], 3)
        self.assertEqual(out["worst_expanded_hot_reads"], 7)

    def test_cycle_rejected(self):
        with self.assertRaisesRegex(ValueError, "Cyclic"):
            measure(xml("<Group><Transform target='x' value='[REFERENCE.t]'/><Reference name='t' source='x' defaultValue='0'/></Group>"))

    def test_unknown_reference_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown Reference"):
            measure(xml("<Group><Transform target='x' value='[REFERENCE.missing]'/></Group>"))

    def test_budgets_only_increase_on_review(self):
        current = measure(xml("<Group><Transform target='angle' value='[MILLISECOND]'/></Group>"))
        expected = dict(current)
        expected["hot_source_reads"] = 0
        self.assertEqual(len(check({"id":current}, {"id":expected})), 1)
        self.assertEqual(check({"id":current}, {"id":current}), [])
        self.assertTrue(check({"id":current}, {}))


if __name__ == "__main__":
    unittest.main()
