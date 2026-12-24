#!/usr/bin/env python3
"""Regenerate the hediff patch and settings menu from the reference definitions."""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
REFERENCES = ROOT / "Hediffs"
PATCH_FILE = ROOT / "Patches" / "PatchHediffDurations.xml"
MENU_FILE = ROOT / "Defs" / "Menu" / "Menu.xml"
SETTING_CLASS = "XmlExtensions.Setting.Text"
DROPDOWN_CLASS = "XmlExtensions.Setting.DropdownButton"
TICKS_PER_DAY = 60_000
TICKS_PER_HOUR = 2_500


def required_text(element: ET.Element, path: str) -> str:
    child = element.find(path)
    if child is None or child.text is None or not child.text.strip():
        raise ValueError(f"Missing {path!r} in {element.tag}")
    return child.text.strip()


def read_references() -> dict[str, dict[str, object]]:
    definitions = {}
    for mod_dir in sorted(path for path in REFERENCES.iterdir() if path.is_dir()):
        for path in sorted(mod_dir.glob("*.xml")):
            root = ET.parse(path).getroot()
            def_name = required_text(root, "defName")
            if def_name in definitions:
                raise ValueError(f"Duplicate hediff {def_name!r}: {path}")

            components = root.find("comps")
            duration_components = [] if components is None else [
                comp
                for comp in components.findall("li")
                if comp.find("disappearsAfterTicks") is not None
            ]
            if len(duration_components) > 1:
                raise ValueError(f"Multiple disappearsAfterTicks components in {path}")

            if duration_components:
                component = duration_components[0]
                duration_text = required_text(component, "disappearsAfterTicks")
                duration_values = [int(value) for value in re.findall(r"\d+", duration_text)]
                if len(duration_values) not in (1, 2):
                    raise ValueError(f"Unsupported duration {duration_text!r} in {path}")
                if len(duration_values) == 2 and duration_values[0] == duration_values[1]:
                    duration_values.pop()
                definitions[def_name] = {
                    "mod_id": mod_dir.name,
                    "label": required_text(root, "label"),
                    "description": required_text(root, "description"),
                    "target": "comps",
                    "component_class": component.get("Class"),
                    "duration_values": duration_values,
                }
                if not definitions[def_name]["component_class"]:
                    raise ValueError(f"Missing component Class in {path}")
                continue

            initial_severity = root.findtext("initialSeverity")
            severity_component = None
            if components is not None:
                severity_component = next(
                    (
                        comp
                        for comp in components.findall("li")
                        if comp.find("severityPerDay") is not None
                    ),
                    None,
                )
            if initial_severity is None or severity_component is None:
                raise ValueError(f"Missing explicit duration in {path}")
            severity_per_day = float(required_text(severity_component, "severityPerDay"))
            if severity_per_day == 0:
                raise ValueError(f"severityPerDay cannot be zero in {path}")
            days = float(initial_severity) / abs(severity_per_day)
            definitions[def_name] = {
                "mod_id": mod_dir.name,
                "label": required_text(root, "label"),
                "description": required_text(root, "description"),
                "target": "initialSeverity",
                "duration_values": [round(days * TICKS_PER_DAY)],
            }

    if not definitions:
        raise ValueError(f"No reference XML files found under {REFERENCES}")
    return definitions


def percent_settings(patch_root: ET.Element, definitions: dict) -> dict[str, str]:
    settings = {}
    for setting in patch_root.iter():
        if setting.get("Class") != "XmlExtensions.UseSetting":
            continue
        key = required_text(setting, "key")
        default_value = setting.find("defaultValue")
        if default_value is None:
            raise ValueError(f"Missing defaultValue for setting {key!r}")
        default_value.text = "1"
        apply = setting.find("apply")
        xpath = None if apply is None else apply.find(".//xpath")
        if xpath is None or xpath.text is None:
            raise ValueError(f"Missing xpath for setting {key!r}")
        match = re.search(r'HediffDef\[defName="([^"]+)"\]', xpath.text)
        if match is None:
            raise ValueError(f"Cannot identify hediff for setting {key!r}")
        def_name = match.group(1)
        if def_name not in definitions:
            raise ValueError(f"Patch references unknown hediff {def_name!r}")

        reference = definitions[def_name]
        if reference["target"] == "comps":
            target = (
                f'/comps/li[@Class="{reference["component_class"]}"]'
                "/disappearsAfterTicks"
            )
        else:
            target = "/initialSeverity"
        xpath.text = f'/Defs/HediffDef[defName="{def_name}"]{target}'
        if key in settings:
            raise ValueError(f"Duplicate percent setting {key!r}")
        settings[key] = def_name
    return settings


def classify_time_key(key: str) -> tuple[str, int] | None:
    suffixes = (
        ("DaysMin", "days", 0),
        ("DaysMax", "days", 1),
        ("HoursMin", "hours", 0),
        ("HoursMax", "hours", 1),
        ("TicksMin", "ticks", 0),
        ("TicksMax", "ticks", 1),
        ("Min", "ticks", 0),
        ("Max", "ticks", 1),
        ("Days", "days", 0),
        ("Hours", "hours", 0),
        ("Ticks", "ticks", 0),
    )
    for suffix, unit, index in suffixes:
        if key.endswith(suffix):
            return unit, index
    return None


def action_value(key: str, values: list[int]) -> str:
    classification = classify_time_key(key)
    if classification is None:
        raise ValueError(f"Cannot determine duration unit for action {key!r}")
    unit, index = classification
    if index >= len(values):
        raise ValueError(f"Action {key!r} needs duration value {index + 1}")
    value = values[index]
    if unit == "days":
        value /= TICKS_PER_DAY
    elif unit == "hours":
        value /= TICKS_PER_HOUR
    return format(value, ".7g")


def companion_key(
    key: str,
    source_unit: str,
    target_unit: str,
    index: int,
    count: int,
) -> str:
    if count == 1:
        source_suffix = source_unit.capitalize()
        target_suffix = target_unit.capitalize()
    else:
        suffixes = {
            "ticks": ("TicksMin", "TicksMax", "Min", "Max"),
            "days": ("DaysMin", "DaysMax"),
            "hours": ("HoursMin", "HoursMax"),
        }[source_unit]
        source_suffix = next((suffix for suffix in suffixes if key.endswith(suffix)), "")
        if not source_suffix:
            raise ValueError(f"Cannot derive companion duration key from {key!r}")
        target_suffix = {
            "ticks": ("Min", "Max"),
            "days": ("DaysMin", "DaysMax"),
            "hours": ("HoursMin", "HoursMax"),
        }[target_unit][index]
    return key[: -len(source_suffix)] + target_suffix


def make_action(key: str, value: str, percent_key: str, mod_id: str) -> ET.Element:
    attributes = {"Class": "XmlExtensions.Action.SetSetting"}
    if mod_id != "Ludeon.RimWorld.Core":
        attributes["MayRequire"] = mod_id
    action = ET.Element("li", attributes)
    action.text = "\n        "
    for tag, text in (
        ("key", key),
        ("value", value),
        ("value2", percent_key),
        ("isKey2", "true"),
        ("operation", "*"),
    ):
        child = ET.SubElement(action, tag)
        child.text = text
        child.tail = "\n        "
    return action


def sync_time_actions(menu_root: ET.Element, settings: dict, definitions: dict) -> None:
    action_list = menu_root.find(".//onFrameActions")
    if action_list is None:
        raise ValueError("Menu.xml has no onFrameActions section")

    for percent_key, def_name in settings.items():
        existing = [
            action
            for action in action_list.findall("li")
            if action.findtext("value2") == percent_key
        ]
        if not existing:
            raise ValueError(f"No duration actions for setting {percent_key!r}")
        values = definitions[def_name]["duration_values"]
        keys_by_unit = {"ticks": {}, "days": {}, "hours": {}}
        for action in existing:
            key = required_text(action, "key")
            classification = classify_time_key(key)
            if classification is not None:
                unit, index = classification
                keys_by_unit[unit][index] = key

        complete_units = [
            unit for unit, keys in keys_by_unit.items() if len(keys) == len(values)
        ]
        if not complete_units:
            raise ValueError(f"Duration actions do not match {def_name!r}")
        source_unit = complete_units[0]
        for target_unit in keys_by_unit:
            for index in range(len(values)):
                if index in keys_by_unit[target_unit]:
                    continue
                source_key = keys_by_unit[source_unit][index]
                new_key = companion_key(
                    source_key,
                    source_unit,
                    target_unit,
                    index,
                    len(values),
                )
                new_action = make_action(
                    new_key,
                    action_value(new_key, values),
                    percent_key,
                    definitions[def_name]["mod_id"],
                )
                action_children = list(action_list)
                last_index = max(action_children.index(action) for action in existing)
                new_action.tail = existing[-1].tail
                action_list.insert(last_index + 1, new_action)
                existing.append(new_action)
                keys_by_unit[target_unit][index] = new_key

        for action in existing:
            action_key = required_text(action, "key")
            value = action_value(action_key, values)
            if value is not None:
                value_node = action.find("value")
                if value_node is None:
                    raise ValueError(f"Missing value for action {action_key!r}")
                value_node.text = value


def duration_tokens(keys: dict[int, str], count: int, unit: str) -> str:
    if set(keys) != set(range(count)):
        raise ValueError(f"Missing {unit} duration actions")
    tokens = [f"{{{keys[index]}}}" for index in range(count)]
    return tokens[0] if count == 1 else f"{tokens[0]}–{tokens[1]}"


def update_menu(menu_root: ET.Element, settings: dict, definitions: dict) -> None:
    settings_node = menu_root.find(".//settings")
    if settings_node is None:
        raise ValueError("Menu.xml has no settings section")
    settings_items = list(settings_node)
    resplice_headers = [
        item
        for item in settings_items
        if item.get("Class") == SETTING_CLASS
        and item.get("MayRequire") == "ReSplice.XOTR.Core"
        and item.findtext("font") == "Medium"
    ]
    if len(resplice_headers) != 1:
        raise ValueError(
            f"Expected one ReSplice Core header, found {len(resplice_headers)}"
        )
    resplice_text = resplice_headers[0].find("text")
    if resplice_text is None:
        raise ValueError("ReSplice Core header has no text element")
    resplice_text.text = "ReSplice Core"
    resplice_keys = resplice_headers[0].find("keys")
    if resplice_keys is not None:
        resplice_headers[0].remove(resplice_keys)

    seen = set()
    for index, item in enumerate(settings_items):
        if item.get("Class") != DROPDOWN_CLASS:
            continue
        key = required_text(item, "key")
        def_name = settings.get(key)
        if def_name is None:
            raise ValueError(f"No patch mapping for menu setting {key!r}")
        seen.add(def_name)
        definition = definitions[def_name]

        default_value = item.find("defaultValue")
        if default_value is None:
            raise ValueError(f"Missing defaultValue for menu setting {key!r}")
        default_value.text = "1"

        label = item.find("label")
        if label is not None:
            source_label = str(definition["label"])
            label.text = source_label[0].upper() + source_label[1:]

        description_item = None
        for candidate in settings_items[index + 1 :]:
            if candidate.get("Class") == DROPDOWN_CLASS:
                break
            if (
                candidate.get("Class") == SETTING_CLASS
                and candidate.findtext("text", "").lstrip().startswith("<b>")
            ):
                description_item = candidate
                break
        if description_item is None:
            raise ValueError(f"No description setting follows {key!r}")
        text_node = description_item.find("text")
        if text_node is None or text_node.text is None:
            raise ValueError(f"Missing text for menu description {key!r}")
        action_keys = {
            "ticks": {},
            "days": {},
            "hours": {},
        }
        duration_values = definition["duration_values"]
        for action in menu_root.findall(".//onFrameActions/li"):
            if action.findtext("value2") != key:
                continue
            action_key = required_text(action, "key")
            classification = classify_time_key(action_key)
            if classification is not None:
                unit, value_index = classification
                action_keys[unit][value_index] = action_key
        ticks = duration_tokens(action_keys["ticks"], len(duration_values), "ticks")
        days = duration_tokens(action_keys["days"], len(duration_values), "days")
        hours = duration_tokens(action_keys["hours"], len(duration_values), "hours")
        source_label = str(definition["label"])
        title = source_label[0].upper() + source_label[1:]
        header = f"<b>{title} - {ticks} ticks, {days} days or {hours} hours</b>"
        description = str(definition["description"]).replace("\\n", "\n")
        text_node.text = f"{header}\n\n{description}\n"

        keys_node = description_item.find("keys")
        if keys_node is not None:
            for child in list(keys_node):
                keys_node.remove(child)
            action_keys = [
                action.findtext("key")
                for action in menu_root.findall(".//onFrameActions/li")
                if action.findtext("value2") == key
            ]
            for action_key in action_keys:
                child = ET.SubElement(keys_node, "li")
                child.text = action_key
                child.tail = "\n          "
            if action_keys:
                keys_node[-1].tail = "\n        "

    if seen != set(definitions):
        missing = sorted(set(definitions) - seen)
        extra = sorted(seen - set(definitions))
        raise ValueError(f"Menu/reference mismatch; missing={missing}, extra={extra}")


def render_xml(root: ET.Element, original: str) -> str:
    declaration = original.splitlines()[0]
    newline = "\r\n" if "\r\n" in original else "\n"
    rendered = declaration + "\n" + ET.tostring(root, encoding="unicode") + "\n"
    return rendered.replace("\n", newline)


def write_updated(path: Path, root: ET.Element) -> None:
    with path.open("r", encoding="utf-8", newline="") as stream:
        original = stream.read()
    rendered = render_xml(root, original)
    with path.open("w", encoding="utf-8", newline="") as stream:
        stream.write(rendered)


def main() -> int:
    try:
        definitions = read_references()
        patch_root = ET.parse(PATCH_FILE).getroot()
        menu_root = ET.parse(MENU_FILE).getroot()
        settings = percent_settings(patch_root, definitions)
        if set(settings.values()) != set(definitions):
            missing = sorted(set(definitions) - set(settings.values()))
            extra = sorted(set(settings.values()) - set(definitions))
            raise ValueError(f"Patch/reference mismatch; missing={missing}, extra={extra}")
        sync_time_actions(menu_root, settings, definitions)
        update_menu(menu_root, settings, definitions)
        write_updated(PATCH_FILE, patch_root)
        write_updated(MENU_FILE, menu_root)
    except (OSError, ET.ParseError, ValueError) as error:
        print(f"regenerate.py: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())