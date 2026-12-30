#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Publisher must preserve only exact, typed dedicated companion bindings."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from wearhyst import customization_metadata


class LiveProviderTest(unittest.TestCase):
    def check_metadata(self, label, component, primary_type="RANGED_VALUE", types="RANGED_VALUE EMPTY", default="EMPTY"):
        with TemporaryDirectory() as work:
            src = Path(work)
            (src / "res/raw").mkdir(parents=True)
            (src / "res/values").mkdir(parents=True)
            (src / "res/raw/watchface.xml").write_text(
                f'<WatchFace><Metadata key="CLOCK_TYPE" value="DIGITAL"/><Scene>'
                f'<ComplicationSlot slotId="1" displayName="{label}" supportedTypes="{types}">'
                f'<DefaultProviderPolicy primaryProvider="{component}" primaryProviderType="{primary_type}" '
                f'defaultSystemProvider="{default}" defaultSystemProviderType="EMPTY"/>'
                f'<Complication type="RANGED_VALUE"/><Complication type="EMPTY"/>'
                f'</ComplicationSlot></Scene></WatchFace>'
            )
            (src/"res/values/strings.xml").write_text(f'<resources><string name="{label}">Real data</string></resources>')
            return customization_metadata("fixture", src)

    def test_exact_components(self):
        for name, service in (("live_calendar_window", "CalendarWindowDataSource"), ("live_waymark_route", "WaymarkRouteDataSource")):
            with self.subTest(name=name):
                component = f"studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.{service}"
                self.assertIn("EMPTY+RANGED_VALUE", self.check_metadata(name, component))
                with self.assertRaises(AssertionError):
                    self.check_metadata(name, component + "Wrong")
                with self.assertRaises(AssertionError):
                    self.check_metadata(name, component, primary_type="SHORT_TEXT")
                with self.assertRaises(AssertionError):
                    self.check_metadata(name, component, types="EMPTY")
                with self.assertRaises(AssertionError):
                    self.check_metadata(name, component, default="STEP_COUNT")


if __name__ == "__main__":
    unittest.main()
