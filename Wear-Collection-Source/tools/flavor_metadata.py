# SPDX-License-Identifier: Apache-2.0
"""Validate native WFF preset groups separately from individual settings."""
from __future__ import annotations

from xml.etree import ElementTree as E


SETTING_TYPES = {"ColorConfiguration", "ListConfiguration", "BooleanConfiguration"}


def validate_flavors(root: E.Element, info: E.Element, metadata: dict | None, labels: dict[str, str] | None = None) -> None:
    user = root.find("UserConfigurations")
    if user is None:
        raise ValueError("Missing UserConfigurations")
    containers = user.findall("Flavors")
    support = info.find("FlavorsSupported")
    enabled = support is not None and support.get("value", "").lower() == "true"
    if not containers:
        if metadata is not None or enabled:
            raise ValueError("Flavor metadata/flag without native Flavors")
        return
    if len(containers) != 1 or not isinstance(metadata, dict) or not enabled:
        raise ValueError("Native Flavors require one matching metadata group and FlavorsSupported")
    multiple = info.find("MultipleInstancesAllowed")
    if multiple is None or multiple.get("value", "").lower() != "true":
        raise ValueError("Native Flavors require MultipleInstancesAllowed")

    settings = {}
    for config in user:
        if config.tag not in SETTING_TYPES:
            continue
        ids = {child.get("id") for child in config}
        if config.tag == "BooleanConfiguration" and not ids:
            ids = {"TRUE", "FALSE"}
        settings[config.get("id")] = ids

    flavors = containers[0]
    options = metadata.get("options")
    if not isinstance(options, list) or len(options) != len(flavors) or not options:
        raise ValueError("Flavor metadata option count mismatch")
    ids = set()
    for flavor, entry in zip(flavors, options):
        ident = flavor.get("id")
        if flavor.tag != "Flavor" or not ident or ident in ids or entry.get("id") != ident:
            raise ValueError("Invalid, duplicate or mismatched Flavor ID")
        ids.add(ident)
        native_label = flavor.get("displayName")
        published_label = entry.get("label")
        resolved_label = (labels or {}).get((native_label or "").removeprefix("@string/"))
        if not native_label or not published_label or published_label not in (native_label, resolved_label):
            raise ValueError("Flavor label missing or inconsistent")
        configurations = {}
        for binding in flavor:
            # This catalogue currently supports preset setting bindings. Provider
            # overrides need a separate transport/inventory contract, do not
            # silently count them as newly authored scene slots.
            if binding.tag != "Configuration":
                raise ValueError("Unsupported Flavor provider override; explicitly extend the metadata contract")
            key, value = binding.get("id"), binding.get("optionId")
            if key not in settings or key in configurations or value not in settings[key]:
                raise ValueError("Unknown or duplicate Flavor configuration binding")
            configurations[key] = value
        if not configurations or entry.get("configurations") != configurations:
            raise ValueError("Flavor metadata binding mismatch")
    if flavors.get("defaultValue") not in ids or metadata.get("default") != flavors.get("defaultValue"):
        raise ValueError("Invalid Flavor default")
