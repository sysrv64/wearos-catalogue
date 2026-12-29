#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from wearhyst import customization_metadata
from color_bindings import color_result_leaves


class ColorBindingsTest(unittest.TestCase):
    a = '[CONFIGURATION.accent.0]'
    b = '[CONFIGURATION.accent.1]'
    ternary = f'[DAY] > 0 ? {a} : {b}'

    def test_direct_and_nested_results(self):
        self.assertEqual(color_result_leaves(self.a), [self.a])
        self.assertEqual(color_result_leaves(f'({self.ternary})'), [self.a, self.b])
        self.assertEqual(color_result_leaves(f'[DAY] > 0 ? ({self.a}) : [DAY] > 1 ? ({self.b}) : colorRgb(5, 25, 90)'),
                         [self.a, self.b])
        self.assertEqual(color_result_leaves(f'[DAY] > 0 ? ({self.a}) : [DAY] > 1 ? ({self.b}) : "#112233"'),
                         [self.a, self.b])
        self.assertEqual(color_result_leaves(f'[DAY] > 0 ? ({self.a}) : colorArgb(255, 5, 25, 90)'), [self.a])

    def test_arithmetic_and_other_nonresult_uses(self):
        for expression in [f'({self.ternary}) + 1', f'floor({self.ternary})',
                           f'[DAY] > 0 ? {self.a} + 1 : {self.b}',
                           f'"? {self.a} : {self.b} )"',
                           f'({self.ternary}', '(' * 33 + self.ternary + ')' * 33]:
            with self.subTest(expression=expression):
                self.assertEqual(color_result_leaves(expression), [])
        # The real eligibility checker counts every occurrence in the original
        # source; the predicate's occurrence is intentionally not a proven leaf.
        self.assertEqual(color_result_leaves(f'{self.a} > 0 ? {self.a} : {self.b}'),
                         [self.a, self.b])


    def test_real_publisher_eligibility(self):
        def palette_count(expression):
            root = ET.Element('WatchFace')
            ET.SubElement(root, 'Metadata', {'key': 'CLOCK_TYPE', 'value': 'DIGITAL'})
            user = ET.SubElement(root, 'UserConfigurations')
            color = ET.SubElement(user, 'ColorConfiguration', {'id': 'accent', 'defaultValue': 'base'})
            ET.SubElement(color, 'ColorOption', {'id': 'base', 'colors': '#123456 #ABCDEF'})
            scene = ET.SubElement(root, 'Scene')
            fill = ET.SubElement(scene, 'Fill', {'color': '#FFFFFF'})
            ET.SubElement(fill, 'Transform', {'target': 'color', 'value': expression})
            with TemporaryDirectory() as work:
                src = Path(work)
                (src / 'res/raw').mkdir(parents=True)
                (src / 'res/values').mkdir(parents=True)
                ET.ElementTree(root).write(src / 'res/raw/watchface.xml', encoding='utf-8')
                (src / 'res/values/strings.xml').write_text('<resources/>')
                return int(customization_metadata('fixture', src).split('|')[2])
        self.assertEqual(palette_count(self.ternary), 2)
        self.assertEqual(palette_count(f'({self.ternary}) + 1'), 0)
        self.assertEqual(palette_count(f'floor({self.ternary})'), 0)
        self.assertEqual(palette_count(f'"? {self.a} : {self.b} )"'), 0)
        self.assertEqual(palette_count(f'{self.a} > 0 ? {self.a} : {self.b}'), 0)


if __name__ == '__main__':
    unittest.main()
