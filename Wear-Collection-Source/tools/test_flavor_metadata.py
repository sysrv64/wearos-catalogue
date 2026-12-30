# SPDX-License-Identifier: Apache-2.0
import copy
import unittest
from xml.etree import ElementTree as E

from flavor_metadata import validate_flavors

XML = """<WatchFace><UserConfigurations>
<ColorConfiguration id="ring" defaultValue="a"><ColorOption id="a" colors="#ffffff"/><ColorOption id="b" colors="#000000"/></ColorConfiguration>
<ListConfiguration id="mode" defaultValue="classic"><ListOption id="classic"/><ListOption id="split"/></ListConfiguration>
<Flavors defaultValue="classic"><Flavor id="classic" displayName="Classic"><Configuration id="ring" optionId="a"/><Configuration id="mode" optionId="classic"/></Flavor>
<Flavor id="split" displayName="Split"><Configuration id="ring" optionId="b"/><Configuration id="mode" optionId="split"/></Flavor></Flavors>
</UserConfigurations><Scene/></WatchFace>"""
INFO = """<WatchFaceInfo><MultipleInstancesAllowed value="true"/><FlavorsSupported value="true"/></WatchFaceInfo>"""
META = {"default":"classic","options":[{"id":"classic","label":"Classic","configurations":{"ring":"a","mode":"classic"}},{"id":"split","label":"Split","configurations":{"ring":"b","mode":"split"}}]}


class FlavorMetadataTest(unittest.TestCase):
    def test_native_presets(self):
        validate_flavors(E.fromstring(XML), E.fromstring(INFO), META)

    def test_native_resource_label(self):
        root=E.fromstring(XML.replace('displayName="Classic"', 'displayName="preset_classic"'))
        mixed=copy.deepcopy(META)
        validate_flavors(root,E.fromstring(INFO),mixed,{"preset_classic":"Classic"})
        with self.assertRaisesRegex(ValueError,"label"):
            validate_flavors(root,E.fromstring(INFO),mixed,{"preset_classic":"Wrong"})

    def test_invalid_reference(self):
        with self.assertRaisesRegex(ValueError,"binding"):
            validate_flavors(E.fromstring(XML.replace('optionId="b"', 'optionId="c"')), E.fromstring(INFO), META)

    def test_mismatch(self):
        other = copy.deepcopy(META)
        other["options"][0]["configurations"]["mode"] = "split"
        with self.assertRaisesRegex(ValueError,"metadata binding mismatch"):
            validate_flavors(E.fromstring(XML), E.fromstring(INFO), other)

    def test_disabled_flags(self):
        with self.assertRaisesRegex(ValueError,"FlavorsSupported"):
            validate_flavors(E.fromstring(XML), E.fromstring(INFO.replace('FlavorsSupported value="true"', 'FlavorsSupported value="false"')), META)

    def test_default(self):
        with self.assertRaisesRegex(ValueError,"default"):
            validate_flavors(E.fromstring(XML.replace('Flavors defaultValue="classic"', 'Flavors defaultValue="missing"')), E.fromstring(INFO), META)


if __name__ == "__main__":
    unittest.main()
