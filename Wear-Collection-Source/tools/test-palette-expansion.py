#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Strict structural contract for authored colorways and native accents.

Checks actual canonical WFF and editor metadata; never claims pixel faithfulness
or device behavior. The optional previous-source comparison also ensures the
palette pass introduced no extra generated bitmap records.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

TOKEN = re.compile(r'\[CONFIGURATION\.accent_palette\.(\d+)\]')
RGB = re.compile(r'#[0-9A-F]{6}')
COLOR_ATTRS = {'color', 'tintColor', 'backgroundColor', 'colors'}

def verify(root, policy, metadata, strings):
    configs = root.find('UserConfigurations')
    settings = metadata['editor']['settings']
    by_id = {c.get('id'): c for c in configs}
    assert len(by_id) == len(configs), 'duplicate configuration identity'
    opts = {c.get('id'): {x.get('id') for x in c} for c in configs}
    xml = "\n".join(value for node in root.iter() for value in [node.text or "", *node.attrib.values()])
    actual = {s['id']: s for s in settings}
    count = 0
    for spec in policy['settings']:
        key = spec['id']
        added = [opt[0] for opt in spec['options']]
        if spec.get('custom_mode'):
            added.append('custom_accents')
        cfg = by_id[key]
        assert cfg.tag == 'ListConfiguration'
        assert len(opts[key]) == len(cfg), f'{key}: duplicate option'
        assert [o.get('id') for o in cfg] == [o['id'] for o in actual[key]['options']]
        assert cfg.get('defaultValue') == actual[key]['default']
        for option in added:
            assert option in opts[key], f'{key}: missing new option {option}'
            match = re.compile(r'\[CONFIGURATION\.' + re.escape(key) + r'\]\)?\s*==\s*"'
                               + re.escape(option) + r'"')
            assert match.search(xml), f'{key}/{option}: declared but not used'
            label = next(x.get('displayName') for x in cfg if x.get('id') == option)
            assert label in strings, f'missing option label {label}'
            count += 1
    roles = policy.get('roles', [])
    if roles:
        colors = by_id['accent_palette']
        assert colors.tag == 'ColorConfiguration'
        assert colors.get('defaultValue') == 'original'
        expected = [('original', roles)] + [(p[0], p[2]) for p in policy['native_presets']]
        assert [(x.get('id'), x.get('colors').split()) for x in colors] == expected
        assert len({tuple(c) for _, c in expected}) == len(expected), 'duplicate native palette'
        assert all(len(c) == len(roles) and all(RGB.fullmatch(x) for x in c) for _, c in expected)
        found = set()
        for n in root.iter():
            for attr, value in n.attrib.items():
                for match in TOKEN.finditer(value):
                    assert attr in COLOR_ATTRS or (n.tag == 'Transform' and attr == 'value'
                         and n.get('target') in COLOR_ATTRS), f'non-color role use: {n.tag}/{attr}'
                    found.add(int(match.group(1)))
        assert found == set(range(len(roles))), 'unused native role'
        for x in colors:
            assert x.get('displayName') in strings
        count += len(expected) - 1
    else:
        assert 'accent_palette' not in by_id
    for condition in root.iter('Condition'):
        expr = condition.find('Expressions')
        if expr is None:
            continue
        names = [x.get('name') for x in expr]
        assert len(names) == len(set(names)), 'duplicate condition expression'
        compares = [x.get('expression') for x in condition.findall('Compare')]
        for name in names:
            if '_x_' in name:
                assert name in compares, f'unreachable palette branch: {name}'
    for f in root.iter('HsbFilter'):
        if re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',f.get('hueRotate','')):
            assert 0 <= float(f.get('hueRotate')) < 360
    return count

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--previous', type=Path)
    args = parser.parse_args()
    count = options = 0
    for policy_file in sorted(args.source.glob('*/source/palette-expansion.json')):
        face = policy_file.parent.parent
        root = ET.parse(face/'res/raw/watchface.xml').getroot()
        policy = json.loads(policy_file.read_text())
        metadata = json.loads((face/'face.json').read_text())
        strings = {x.get('name') for x in ET.parse(face/'res/values/strings.xml').getroot()}
        result = verify(root, policy, metadata, strings)
        if args.previous:
            assert (face/'generated-assets.json').read_bytes() == (
                args.previous/face.name/'generated-assets.json').read_bytes(), 'asset manifest changed'
        # Negative control: remove a known option, leaving policy intact.
        changed = copy.deepcopy(root)
        spec = policy['settings'][0]
        chosen = spec['options'][0][0] if spec['options'] else 'custom_accents'
        config = changed.find(f"UserConfigurations/*[@id='{spec['id']}']")
        config.remove(config.find(f"*[@id='{chosen}']"))
        try:
            verify(changed, policy, metadata, strings)
        except AssertionError:
            pass
        else:
            raise AssertionError(f'{face.name}: missing option control not detected')
        count += 1
        options += result
        print(face.name, result, 'new palette choices checked')
    assert count == 21, f'expected 21 palette expansion recipes, got {count}'
    print(f'PASS {count} expanded faces, {options} new palette/custom choices; all negative controls rejected')

if __name__ == '__main__':
    main()
