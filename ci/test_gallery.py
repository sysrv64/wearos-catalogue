#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise catalogue refresh, classification and exact WebP gallery output."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from gallery import read_catalogue, render_sheet, save_webp


class GalleryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.catalog = {
            "schema_version": 1,
            "style_groups": [{"id": "pixel"}, {"id": "nature"}],
            "faces": [],
        }
        self.add_face("zebra", ["pixel", "nature"], (42, 48, 50, 255))
        self.add_face("aloe", ["nature", "pixel"], (30, 131, 62, 255))
        self.add_face("amber", ["pixel"], (240, 138, 0, 255))

    @staticmethod
    def write_json(path, data):
        path.write_text(json.dumps(data), encoding="utf-8")

    def update_catalogue(self):
        self.write_json(self.source / "catalog.json", self.catalog)

    def add_face(self, face_id, styles, color):
        folder = self.source / face_id
        path = folder / "res/drawable-nodpi/preview.png"
        path.parent.mkdir(parents=True)
        image = Image.new("RGBA", (64, 64), color)
        relative = path.relative_to(folder).as_posix()
        image.save(path)
        self.write_json(
            folder / "face.json",
            {"id": face_id, "kind": "watchface", "files": {"picker_preview": relative}},
        )
        self.refresh_manifest(face_id)
        self.catalog["faces"].append(
            {
                "id": face_id, "name": face_id, "kind": "watchface",
                "metadata": f"{face_id}/face.json", "styles": styles,
            }
        )
        self.update_catalogue()

    def refresh_manifest(self, face_id):
        folder = self.source / face_id
        relative = "res/drawable-nodpi/preview.png"
        with Image.open(folder / relative) as image:
            rgba = image.convert("RGBA")
            record = {
                "path": relative,
                "width": rgba.width,
                "height": rgba.height,
                "rgba_sha256": hashlib.sha256(rgba.tobytes()).hexdigest(),
            }
        self.write_json(folder / "generated-assets.json", {"schema": 1, "files": [record]})

    def render(self):
        return render_sheet(
            self.source, diameter=64, columns=3, gap=8, row_gap=10, margin=4
        )

    def test_group_order_circle_alpha_and_real_pixels(self):
        image, rows = self.render()
        self.assertEqual([[face.id for face in row] for row in rows], [
            ["amber", "zebra"], ["aloe"]
        ])
        self.assertEqual(image.size, (144, 146))
        self.assertEqual(image.getpixel((0, 0)), (0, 0, 0, 0))
        self.assertEqual(image.getpixel((4, 4)), (0, 0, 0, 0))
        self.assertEqual(image.getpixel((36, 36)), (240, 138, 0, 255))
        self.assertEqual(image.getpixel((108, 36)), (42, 48, 50, 255))
        self.assertEqual(image.getpixel((72, 110)), (30, 131, 62, 255))
        self.assertEqual(image.getpixel((72, 36)), (0, 0, 0, 0))
        # There must be coverage antialiasing on the circular rim.
        histogram = image.getchannel("A").histogram()
        self.assertGreater(sum(histogram[1:255]), 0)

    def test_input_order_does_not_change_image_or_webp_bytes(self):
        first, _ = self.render()
        self.catalog["faces"].reverse()
        self.update_catalogue()
        second, _ = self.render()
        self.assertEqual(first.tobytes(), second.tobytes())
        a, b = self.root / "first.webp", self.root / "second.webp"
        self.assertTrue(save_webp(first, a))
        self.assertTrue(save_webp(second, b))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        mtime = a.stat().st_mtime_ns
        self.assertFalse(save_webp(second, a))
        self.assertEqual(a.stat().st_mtime_ns, mtime)
        with Image.open(a) as decoded:
            self.assertEqual(decoded.format, "WEBP")
            self.assertEqual(decoded.convert("RGBA").tobytes(), first.tobytes())

    def test_new_face_appears_once_and_updates_sheet(self):
        first, _ = self.render()
        self.add_face("apricot", ["nature", "pixel"], (212, 89, 25, 255))
        second, rows = self.render()
        self.assertNotEqual(first.tobytes(), second.tobytes())
        self.assertEqual([[face.id for face in row] for row in rows], [
            ["amber", "zebra"], ["aloe", "apricot"]
        ])
        self.assertEqual(len({face.id for row in rows for face in row}), 4)

    def test_preview_change_requires_new_manifest_and_refreshes_output(self):
        image, _ = self.render()
        output = self.root / "gallery.webp"
        save_webp(image, output)
        previous = output.read_bytes()
        path = self.source / "amber/res/drawable-nodpi/preview.png"
        Image.new("RGBA", (64, 64), (11, 22, 33, 255)).save(path)
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.render()
        self.assertEqual(output.read_bytes(), previous)
        self.refresh_manifest("amber")
        updated, _ = self.render()
        self.assertTrue(save_webp(updated, output))
        self.assertNotEqual(output.read_bytes(), previous)
        self.assertEqual(updated.getpixel((36, 36)), (11, 22, 33, 255))

    def test_missing_preview_is_a_hard_failure(self):
        preview = self.source / "zebra/res/drawable-nodpi/preview.png"
        preview.unlink()
        with self.assertRaisesRegex(ValueError, "Missing input"):
            self.render()

    def test_missing_manifest_is_a_hard_failure(self):
        (self.source / "zebra/generated-assets.json").unlink()
        with self.assertRaisesRegex(ValueError, "Missing input"):
            self.render()

    def test_long_primary_style_wraps_before_next_style(self):
        for face_id in ("beetle", "cricket", "dahlia"):
            self.add_face(face_id, ["pixel", "nature"], (33, 66, 99, 255))
        _, rows = self.render()
        self.assertEqual([[face.id for face in row] for row in rows], [
            ["amber", "beetle", "cricket"], ["dahlia", "zebra"], ["aloe"]
        ])

    def test_duplicate_ids_and_unknown_styles_are_not_silently_ignored(self):
        duplicate = self.catalog["faces"][0].copy()
        self.catalog["faces"].append(duplicate)
        self.update_catalogue()
        with self.assertRaisesRegex(ValueError, "duplicate watch face"):
            read_catalogue(self.source)
        self.catalog["faces"].pop()
        self.catalog["faces"][0]["styles"] = ["unknown"]
        self.update_catalogue()
        with self.assertRaisesRegex(ValueError, "unrecognized style"):
            read_catalogue(self.source)

    def test_external_preview_symlink_is_rejected(self):
        preview = self.source / "zebra/res/drawable-nodpi/preview.png"
        external = self.root / "outside.png"
        preview.rename(external)
        preview.symlink_to(external)
        with self.assertRaisesRegex(ValueError, "Symlink input"):
            self.render()


if __name__ == "__main__":
    unittest.main()
