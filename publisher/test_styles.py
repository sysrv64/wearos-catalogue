#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
import copy
import json
import unittest
from pathlib import Path

from styles import style_metadata, description_metadata


class StylesTest(unittest.TestCase):
    def setUp(self):
        self.catalogue = {
            "style_groups": [
                {"id": "future", "labels": {"en": "New style", "ru": "Стиль", "zh": "风格"}},
                {"id": "never", "labels": {"en": "Unused", "ru": "Нет", "zh": "未用"}},
            ],
            "faces": [{"id": "new-face", "styles": ["future"]}, {"id": "another"}],
        }

    def test_future_group_is_signed_without_manager_changes(self):
        data = style_metadata(self.catalogue, {"new-face", "another"})
        self.assertTrue(data.startswith(b"WHS1\nfuture\t"))
        self.assertTrue(data.endswith(b"\tnew-face\n"))
        self.assertNotIn(b"never", data)

    def test_face_membership_can_overlap(self):
        self.catalogue["faces"][0]["styles"].append("never")
        data = style_metadata(self.catalogue, {"new-face", "another"})
        self.assertEqual(2, data.count(b"\tnew-face\n"))

    def test_invalid_groups_and_tags(self):
        for invalid in ["all", "Future", "../unexpected", ""]:
            obj = copy.deepcopy(self.catalogue)
            obj["style_groups"][0]["id"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                style_metadata(obj, {"new-face", "another"})
        for tags in [["unknown"], ["future", "future"], ["all"]]:
            obj = copy.deepcopy(self.catalogue)
            obj["faces"][0]["styles"] = tags
            with self.subTest(tags=tags), self.assertRaises(ValueError):
                style_metadata(obj, {"new-face", "another"})

    def test_label_injection_and_unsigned_member_rejected(self):
        self.catalogue["style_groups"][0]["labels"]["en"] = "bad\u202elabel"
        with self.assertRaises(ValueError):
            style_metadata(self.catalogue, {"new-face", "another"})
        with self.assertRaises(ValueError):
            style_metadata(self.catalogue, {"new-face"})

    def test_real_catalogue_has_all_faces_tagged_and_summary(self):
        root = Path(__file__).resolve().parents[1] / "Wear-Collection-Source"
        cat = json.loads((root / "catalog.json").read_text())
        known = {face["id"] for face in cat["faces"]}
        data = style_metadata(cat, known)
        members = {
            member
            for row in data.decode().splitlines()[1:]
            for member in row.split("\t")[-1].split(",")
        }
        self.assertEqual({face["id"] for face in cat["faces"] if face.get("styles")}, members)
        info = description_metadata({
            face["id"]: json.loads((root / face["metadata"]).read_text())["summary"] for face in cat["faces"]
        })
        self.assertEqual(len(known), len(info.decode().splitlines()) - 1)

    def test_legacy_metadata(self):
        self.assertEqual(b"WHS1\n", style_metadata({"faces": [{"id": "old"}]}, {"old"}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
