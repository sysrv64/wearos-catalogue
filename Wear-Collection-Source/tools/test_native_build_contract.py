"""Regression checks for the source-only native build and verifier contract."""
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from wff_project import native_build_spec

ROOT = Path(__file__).resolve().parents[1]


class NativeBuildContract(unittest.TestCase):
    def test_all_catalogue_faces_use_canonical_output_and_declared_version(self):
        catalog = json.loads((ROOT / "catalog.json").read_text())["faces"]
        names = set()
        versions = Counter()
        for entry in catalog:
            metadata = ROOT / entry["metadata"]
            meta = json.loads(metadata.read_text())
            self.assertNotIn("artifacts", meta)
            version, apk = native_build_spec(metadata.parent)
            self.assertEqual(apk, metadata.parent.name + ".apk")
            self.assertNotIn(apk, names)
            names.add(apk)
            versions[version] += 1
        self.assertEqual(len(names), len(catalog))
        self.assertEqual(sum(versions.values()), len(catalog))
        self.assertEqual(native_build_spec(ROOT / "Raster"), (2, "Raster.apk"))

    def test_reject_inconsistent_sdk_or_duplicate_version(self):
        raw = (ROOT / "Raster" / "AndroidManifest.xml").read_text()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "Synthetic"
            folder.mkdir()
            manifest = folder / "AndroidManifest.xml"
            for bad in (
                raw.replace('minSdkVersion="34"', 'minSdkVersion="36"'),
                raw.replace('targetSdkVersion="36"', 'targetSdkVersion="33"'),
                raw.replace('value="2"', 'value="99"'),
                raw.replace('</application>', '<property android:name="com.google.wear.watchface.format.version" android:value="2"/></application>'),
            ):
                manifest.write_text(bad)
                with self.assertRaises(ValueError):
                    native_build_spec(folder)


if __name__ == "__main__":
    unittest.main()
