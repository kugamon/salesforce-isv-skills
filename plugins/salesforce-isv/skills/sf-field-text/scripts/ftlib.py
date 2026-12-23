"""Shared helpers for the sf-field-text scripts.

The other scripts import this file from their own folder. Nothing here
writes anything; it reads the field inventory, field-meta.xml files and the
config file.
"""

import csv
import json
import os
import re
import xml.etree.ElementTree as ET

MD = "{http://soap.sforce.com/2006/04/metadata}"
HELP_LIMIT, DESC_LIMIT = 510, 1000

# The Fields sheet of the inventory, columns A to N. The scripts find
# columns by these headers, so a sheet with extra columns still works.
COLUMNS = [
    "Object",            # A  object label
    "Field Label",       # B
    "Field API Name",    # C  with the namespace prefix, as subscribers see it
    "Type",              # D
    "Help Text",         # E  the text in the org on the day of the pull
    "Description",       # F
    "New Help Text",     # G  the draft
    "New Description",   # H
    "Notes",             # I  where each fact comes from
    "Status",            # J  formula: which of E and F are filled
    "Group",             # K
    "Object API Name",   # L
    "Source Section",    # M  formula: the object's section in the source of truth
    "Saved to Org",      # N  the date the new text was saved
]


def load_config(path):
    """The project's field text config (templates/field-text-config.json)."""
    if not path:
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def ns_prefix(config):
    ns = (config or {}).get("namespace", "")
    return ns + "__" if ns else ""


def strip_ns(name, config):
    prefix = ns_prefix(config)
    return name[len(prefix):] if prefix and name.startswith(prefix) else name


def _rows_from_values(values, first_row):
    """Rows (dicts keyed by header, plus "_row", the sheet row number) from a
    list of lists whose first list is the header row."""
    if not values:
        return []
    header = [str(h).strip() for h in values[0]]
    rows = []
    for offset, raw in enumerate(values[1:], start=1):
        raw = list(raw) + [""] * (len(header) - len(raw))
        row = {h: ("" if v is None else str(v)) for h, v in zip(header, raw) if h}
        row["_row"] = first_row + offset
        rows.append(row)
    return rows


def read_inventory(path, sheet="Fields"):
    """The inventory's field rows, from an .xlsx (the Fields sheet), a .csv,
    or a saved Google Sheets values result (.json), whose first row is the
    header. A tool result saved as a list whose first item holds the JSON as
    "text" is read too."""
    lower = path.lower()
    if lower.endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            raise SystemExit("reading .xlsx needs openpyxl: pip install openpyxl")
        book = openpyxl.load_workbook(path, data_only=True, read_only=True)
        ws = book[sheet] if sheet in book.sheetnames else book.worksheets[0]
        values = [list(r) for r in ws.iter_rows(values_only=True)]
        return _rows_from_values(values, 1)
    if lower.endswith(".csv"):
        with open(path, encoding="utf-8-sig", newline="") as handle:
            return _rows_from_values(list(csv.reader(handle)), 1)
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, list) and data and isinstance(data[0], dict) and "text" in data[0]:
        text = data[0]["text"]
        data = json.loads(text[text.index("{"):])
    first = 1
    match = re.search(r"![A-Z]+(\d+)", data.get("range", ""))
    if match:
        first = int(match.group(1))
    return _rows_from_values(data.get("values", []), first)


def field_files(paths):
    """Field files under the given folders and files, sorted: a change
    folder's *.AFTER.field-meta.xml, and source-format
    objects/<Object>/fields/*.field-meta.xml files."""
    found = []
    for path in paths:
        if os.path.isdir(path):
            for root, _dirs, names in os.walk(path):
                in_source = os.path.basename(root) == "fields"
                found.extend(os.path.join(root, n) for n in names
                             if n.endswith(".AFTER.field-meta.xml")
                             or (in_source and n.endswith(".field-meta.xml")
                                 and ".BEFORE." not in n))
        elif os.path.exists(path):
            found.append(path)
    return sorted(found)


def element_text(root, tag):
    for child in root:
        if child.tag.rsplit("}", 1)[-1] == tag:
            return child.text or ""
    return ""


def read_field_file(path):
    """A field file's object API name (from its folder, or the file name in a
    change folder), its field name, label, type, Help Text and Description."""
    root = ET.parse(path).getroot()
    name = os.path.basename(path)
    parent = os.path.dirname(os.path.abspath(path))
    if os.path.basename(parent) == "fields":
        obj = os.path.basename(os.path.dirname(parent))
    else:
        obj = name.split(".", 1)[0]
    full = element_text(root, "fullName") or name.split(".field-meta.xml")[0].split(".")[-1]
    return {
        "object": obj,
        "field": full,
        "label": element_text(root, "label") or full,
        "type": element_text(root, "type"),
        "help": element_text(root, "inlineHelpText"),
        "desc": element_text(root, "description"),
    }


def source_field_path(project, obj, field):
    """Where a field's file is in a source-format project. Looks under
    force-app/main/default first, then anywhere in the project."""
    default = os.path.join(project, "force-app", "main", "default", "objects",
                           obj, "fields", field + ".field-meta.xml")
    if os.path.exists(default):
        return default
    for root, _dirs, names in os.walk(project):
        if (os.path.basename(root) == "fields"
                and os.path.basename(os.path.dirname(root)) == obj
                and field + ".field-meta.xml" in names):
            return os.path.join(root, field + ".field-meta.xml")
    return default


def norm(text):
    return (text or "").replace("\r\n", "\n")
