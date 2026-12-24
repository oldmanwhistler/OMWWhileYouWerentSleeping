#!/usr/bin/env python3
"""Regenerate the hediff patch and settings menu from the reference definitions."""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
REFERENCES = ROOT / ".." / "OMWWhileYouWerentSleepingTests" / "Hediffs"
PATCH_FILE = ROOT / "Patches" / "PatchHediffDurations.xml"
MENU_FILE = ROOT / "Defs" / "Menu" / "Menu.xml"
TEST_LIST_FILE = ROOT / ".." / "OMWWhileYouWerentSleepingTests" / "Defs" / "TestHediffs.xml"
SETTING_CLASS = "XmlExtensions.Setting.Text"
BUTTON_CLASS = "XmlExtensions.Setting.Button"
FLOAT_MENU_CLASS = "XmlExtensions.Action.FloatMenu"
TICKS_PER_DAY = 60_000
TICKS_PER_HOUR = 2_500
OUR_MOD_ID = "oldmanwhistler.WhileYouWerentSleeping"
MOD_ORDER = (
    "Ludeon.RimWorld.Core",
    "Ludeon.RimWorld.Biotech",
    "Ludeon.RimWorld.Anomaly",
)
MOD_LABELS = {
    "Ludeon.RimWorld.Biotech": "Biotech",
    "Ludeon.RimWorld.Anomaly": "Anomaly",
    "sarg.alphagenes": "Alpha Genes",
    "vanillaracesexpanded.lycanthrope": "Vanilla Races Expanded - Lycanthrope",
    "Neronix17.Outland.Genetics": "Outland Genetics",
    "ReSplice.XOTR.Core": "ReSplice Core",
}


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
            component_class = severity_component.get("Class")
            if not component_class:
                raise ValueError(f"Missing component Class in {path}")
            severity_per_day = float(required_text(severity_component, "severityPerDay"))
            if severity_per_day == 0:
                raise ValueError(f"severityPerDay cannot be zero in {path}")
            days = float(initial_severity) / abs(severity_per_day)
            definitions[def_name] = {
                "mod_id": mod_dir.name,
                "label": required_text(root, "label"),
                "description": required_text(root, "description"),
                "target": "initialSeverity",
                "component_class": component_class,
                "duration_values": [round(days * TICKS_PER_DAY)],
            }

    if not definitions:
        raise ValueError(f"No reference XML files found under {REFERENCES}")
    return definitions


def ordered_mod_ids(mod_ids: set[str]) -> list[str]:
    ludeon_ids = [mod_id for mod_id in MOD_ORDER if mod_id in mod_ids]
    other_ids = sorted(mod_id for mod_id in mod_ids if mod_id not in MOD_ORDER)
    return ludeon_ids + other_ids


def setting_key(def_name: str) -> str:
    return f"{def_name}Percent"


def duration_action_keys(def_name: str, count: int) -> dict[str, list[str]]:
    if count == 1:
        return {
            "ticks": [f"{def_name}Ticks"],
            "days": [f"{def_name}Days"],
            "hours": [f"{def_name}Hours"],
        }
    if count == 2:
        return {
            "ticks": [f"{def_name}Min", f"{def_name}Max"],
            "days": [f"{def_name}DaysMin", f"{def_name}DaysMax"],
            "hours": [f"{def_name}HoursMin", f"{def_name}HoursMax"],
        }
    raise ValueError(f"Unsupported duration value count: {count}")


def fill_use_setting(
    use_setting: ET.Element,
    def_name: str,
    definition: dict[str, object],
) -> None:
    key = setting_key(def_name)
    ET.SubElement(use_setting, "modId").text = OUR_MOD_ID
    ET.SubElement(use_setting, "key").text = key
    ET.SubElement(use_setting, "defaultValue").text = "1"
    apply = ET.SubElement(use_setting, "apply")
    operation = ET.SubElement(
        apply,
        "Operation",
        {"Class": "XmlExtensions.PatchOperationMath"},
    )
    if definition["target"] == "comps":
        target = (
            f'/comps/li[@Class="{definition["component_class"]}"]'
            "/disappearsAfterTicks"
        )
    else:
        target = "/initialSeverity"
    ET.SubElement(operation, "xpath").text = (
        f'/Defs/HediffDef[defName="{def_name}"]{target}'
    )
    ET.SubElement(operation, "value").text = f"{{{key}}}"
    ET.SubElement(operation, "operation").text = "*"


def build_patch(definitions: dict[str, dict[str, object]]) -> ET.Element:
    patch = ET.Element("Patch")
    defs_by_mod = {}
    for def_name, definition in definitions.items():
        defs_by_mod.setdefault(definition["mod_id"], []).append(def_name)

    for mod_id in ordered_mod_ids(set(defs_by_mod)):
        for def_name in sorted(defs_by_mod[mod_id]):
            definition = definitions[def_name]
            if mod_id == "Ludeon.RimWorld.Core":
                use_setting = ET.SubElement(
                    patch,
                    "Operation",
                    {"Class": "XmlExtensions.UseSetting"},
                )
                fill_use_setting(use_setting, def_name, definition)
                continue

            conditional = ET.SubElement(
                patch,
                "Operation",
                {"Class": "PatchOperationConditional"},
            )
            ET.SubElement(conditional, "xpath").text = (
                f'/Defs/HediffDef[defName="{def_name}"]'
            )
            match = ET.SubElement(
                conditional,
                "match",
                {"Class": "XmlExtensions.UseSetting"},
            )
            fill_use_setting(match, def_name, definition)
    return patch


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


def duration_tokens(keys: dict[int, str], count: int, unit: str) -> str:
    if set(keys) != set(range(count)):
        raise ValueError(f"Missing {unit} duration actions")
    tokens = [f"{{{keys[index]}}}" for index in range(count)]
    return tokens[0] if count == 1 else f"{tokens[0]}–{tokens[1]}"


def build_menu(definitions: dict[str, dict[str, object]]) -> ET.Element:
    menu = ET.Element("Defs")
    menu_def = ET.SubElement(menu, "XmlExtensions.SettingsMenuDef")
    ET.SubElement(menu_def, "defName").text = "WhileYouWerentSleeping"
    ET.SubElement(menu_def, "modId").text = OUR_MOD_ID
    ET.SubElement(menu_def, "label").text = "While You Weren't Sleeping"
    settings = ET.SubElement(menu_def, "settings")

    intro = ET.SubElement(settings, "li", {"Class": SETTING_CLASS})
    ET.SubElement(intro, "text").text = (
        "Choose each hediff's duration percentage independently. "
        "Values apply after restarting this game.\n"
    )
    ET.SubElement(intro, "font").text = "Small"
    ET.SubElement(intro, "anchor").text = "Left"

    definitions_by_mod = {}
    for def_name, definition in definitions.items():
        definitions_by_mod.setdefault(definition["mod_id"], []).append(def_name)

    all_actions = []
    for mod_id in ordered_mod_ids(set(definitions_by_mod)):
        if mod_id != "Ludeon.RimWorld.Core":
            header = ET.SubElement(
                settings,
                "li",
                {"Class": SETTING_CLASS, "MayRequire": mod_id},
            )
            ET.SubElement(header, "text").text = MOD_LABELS.get(mod_id, mod_id)
            ET.SubElement(header, "font").text = "Medium"
            ET.SubElement(header, "anchor").text = "Left"

        for def_name in sorted(definitions_by_mod[mod_id]):
            definition = definitions[def_name]
            key = setting_key(def_name)
            values = definition["duration_values"]
            keys_by_unit = duration_action_keys(def_name, len(values))
            may_require = {} if mod_id == "Ludeon.RimWorld.Core" else {"MayRequire": mod_id}
            button = ET.SubElement(
                settings,
                "li",
                {"Class": BUTTON_CLASS, **may_require},
            )
            label = str(definition["label"])
            display_label = label[0].upper() + label[1:]
            ET.SubElement(button, "label").text = f"{display_label} ({def_name})"
            button_actions = ET.SubElement(button, "actions")
            float_menu = ET.SubElement(
                button_actions,
                "li",
                {"Class": FLOAT_MENU_CLASS},
            )
            ET.SubElement(float_menu, "key").text = key
            ET.SubElement(float_menu, "defaultValue").text = "1"
            options = ET.SubElement(float_menu, "options")
            for percent in (*range(0, 101, 5), 200, 1000):
                option = ET.SubElement(options, "li")
                ET.SubElement(option, "label").text = f"{percent}%"
                ET.SubElement(option, "value").text = format(percent / 100, ".2g")

            description_item = ET.SubElement(
                settings,
                "li",
                {"Class": SETTING_CLASS, **may_require},
            )
            text = ET.SubElement(description_item, "text")
            day_tokens = duration_tokens(
                {index: name for index, name in enumerate(keys_by_unit["days"])},
                len(values),
                "days",
            )
            hour_tokens = duration_tokens(
                {index: name for index, name in enumerate(keys_by_unit["hours"])},
                len(values),
                "hours",
            )
            title = label[0].upper() + label[1:]
            display_key = f"{key}Display"
            description = str(definition["description"]).replace("\\n", "\n")
            text.text = (
                f"<b>{title} ({def_name}) - {{{display_key}}}%</b> --  "
                f"{day_tokens} days or {hour_tokens} hours\n\n"
                f"{description}\n"
            )
            keys = ET.SubElement(description_item, "keys")
            ET.SubElement(keys, "li").text = display_key
            all_actions.append(make_action(display_key, "100", key, mod_id))
            for unit in ("ticks", "days", "hours"):
                for action_key in keys_by_unit[unit]:
                    ET.SubElement(keys, "li").text = action_key
                    all_actions.append(
                        make_action(
                            action_key,
                            action_value(action_key, values),
                            key,
                            mod_id,
                        )
                    )
            ET.SubElement(description_item, "font").text = "Small"
            ET.SubElement(description_item, "anchor").text = "Left"

    restart = ET.SubElement(settings, "li", {"Class": SETTING_CLASS})
    ET.SubElement(restart, "text").text = "Restart the game so changes can apply.\n"
    ET.SubElement(restart, "font").text = "Medium"
    ET.SubElement(restart, "anchor").text = "Middle"

    actions = ET.SubElement(menu_def, "onFrameActions")
    actions.extend(all_actions)
    return menu


def test_mod_suffix(mod_id: str) -> str:
    if mod_id.startswith("Ludeon.RimWorld."):
        return mod_id.rsplit(".", 1)[1]

    label = MOD_LABELS.get(mod_id)
    if label is not None:
        if " - " in label:
            family, variant = label.split(" - ", 1)
            acronym = "".join(word[0].upper() for word in family.split())
            return acronym + "".join(variant.split())
        if label.endswith(" Core"):
            return label[: -len(" Core")].replace(" ", "")
        return label.replace(" ", "")

    return "".join(
        part[0].upper() + part[1:]
        for part in mod_id.split(".")[1:]
        if part
    )


def write_test_list(definitions: dict[str, dict[str, object]]) -> None:
    test_list = ET.Element("Defs")
    definitions_by_mod = {}
    for def_name, definition in definitions.items():
        definitions_by_mod.setdefault(definition["mod_id"], []).append(def_name)

    for mod_id in ordered_mod_ids(set(definitions_by_mod)):
        def_names = definitions_by_mod[mod_id]
        mod_list = ET.SubElement(
            test_list,
            "OMW_WhileYouWerentSleepingHediffs",
            {"MayRequire": mod_id},
        )
        ET.SubElement(mod_list, "defName").text = (
            f"OMW_WhileYouWerentSleepingHediffs_{test_mod_suffix(mod_id)}"
        )
        hediff_list = ET.SubElement(mod_list, "list")
        for def_name in sorted(def_names):
            definition = definitions[def_name]
            hediff = ET.SubElement(hediff_list, "li")
            ET.SubElement(hediff, "hediff").text = def_name
            ET.SubElement(hediff, "class").text = str(definition["component_class"])

    ET.indent(test_list, space="  ")
    output = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        + ET.tostring(test_list, encoding="unicode")
        + "\n"
    )
    with TEST_LIST_FILE.open("w", encoding="utf-8", newline="") as stream:
        stream.write(output)


def write_generated_xml(path: Path, root: ET.Element) -> None:
    ET.indent(root, space="  ")
    output = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        + ET.tostring(root, encoding="unicode")
        + "\n"
    )
    with path.open("w", encoding="utf-8", newline="") as stream:
        stream.write(output)


def main() -> int:
    try:
        definitions = read_references()
        patch_root = build_patch(definitions)
        menu_root = build_menu(definitions)
        write_test_list(definitions)
        write_generated_xml(PATCH_FILE, patch_root)
        write_generated_xml(MENU_FILE, menu_root)
    except (OSError, ET.ParseError, ValueError) as error:
        print(f"regenerate.py: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())