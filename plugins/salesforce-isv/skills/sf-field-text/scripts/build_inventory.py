#!/usr/bin/env python3
"""Build the field inventory workbook for a managed package's custom fields.

Two sources, use one:

  --project DIR   A source-format project that holds the package's objects:
                  a 2GP package repo, or a retrieve from the 1GP packaging org
                  (sf project retrieve start). Reads every
                  objects/<Object>/fields/*.field-meta.xml custom field and the
                  object's <Object>.object-meta.xml for its label and whether
                  it is a (protected) custom setting.

  --tooling DIR   Saved Tooling API query results (JSON files) from the
                  queries in references/inventory.md: EntityDefinition,
                  FieldDefinition and EntityParticle. Records are matched by
                  object and field API name.

    python3 -I build_inventory.py --project ./pkg --config field-text-config.json --out "Field Inventory.xlsx"
    python3 -I build_inventory.py --tooling ./pull --config field-text-config.json --out "Field Inventory.xlsx"

The workbook has four sheets: About, By Object, Fields (columns A to N, see
ftlib.COLUMNS) and Sources. Columns E and F hold the text on the day of the
pull and are never drafted into; drafts go in G and H. An output path ending
in .csv writes the Fields columns only.

Needs openpyxl for .xlsx (pip install openpyxl).
"""

import argparse
import csv
import datetime
import glob
import json
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftlib  # noqa: E402


def from_project(project, config):
    prefix = ftlib.ns_prefix(config)
    objects, fields = {}, []
    for obj_dir in sorted(glob.glob(os.path.join(project, "**", "objects", "*"), recursive=True)):
        if not os.path.isdir(obj_dir):
            continue
        api = os.path.basename(obj_dir)
        meta = os.path.join(obj_dir, api + ".object-meta.xml")
        label, setting, protected = "", False, False
        if os.path.exists(meta):
            root = ET.parse(meta).getroot()
            label = ftlib.element_text(root, "label")
            setting = bool(ftlib.element_text(root, "customSettingsType"))
            protected = ftlib.element_text(root, "visibility") == "Protected"
        full_api = api
        if api.endswith("__c") and prefix and api.count("__") == 1:
            full_api = prefix + api
        for path in sorted(glob.glob(os.path.join(obj_dir, "fields", "*.field-meta.xml"))):
            f = ftlib.read_field_file(path)
            if not f["field"].endswith("__c"):
                continue  # standard fields aren't the package's
            if prefix and f["field"].count("__") == 2 and not f["field"].startswith(prefix):
                continue  # another package's field
            name = f["field"]
            if prefix and name.count("__") == 1:
                name = prefix + name
            fields.append({"object_api": full_api, "field_api": name, "label": f["label"],
                           "type": f["type"], "help": f["help"], "desc": f["desc"]})
        if any(x["object_api"] == full_api for x in fields):
            objects[full_api] = {"label": label or api, "setting": setting, "protected": protected}
    return objects, fields, "Package source: " + os.path.abspath(project)


def _records(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, list) and data and isinstance(data[0], dict) and "text" in data[0]:
        text = data[0]["text"]
        data = json.loads(text[text.index("{"):])
    if isinstance(data, dict):
        return data.get("records", [])
    return data if isinstance(data, list) else []


def from_tooling(folder, config):
    objects, merged = {}, {}
    for path in sorted(glob.glob(os.path.join(folder, "**", "*.json"), recursive=True)):
        for rec in _records(path):
            kind = (rec.get("attributes") or {}).get("type", "")
            if kind == "EntityDefinition":
                objects.setdefault(rec["QualifiedApiName"], {}).update(
                    {"label": rec.get("Label") or rec["QualifiedApiName"],
                     "setting": bool(rec.get("IsCustomSetting"))})
                continue
            if kind not in ("FieldDefinition", "EntityParticle"):
                continue
            ent = rec.get("EntityDefinition") or {}
            obj = ent.get("QualifiedApiName")
            if not obj:
                sys.exit(f"{path}: select EntityDefinition.QualifiedApiName in the {kind} query")
            if ent.get("Label"):
                objects.setdefault(obj, {}).setdefault("label", ent["Label"])
            key = (obj, rec["QualifiedApiName"])
            row = merged.setdefault(key, {"object_api": obj, "field_api": key[1], "label": "",
                                          "type": "", "help": "", "desc": "", "_seen": set()})
            row["_seen"].add(kind)
            if kind == "FieldDefinition":
                row["label"] = rec.get("Label") or row["label"]
                row["type"] = rec.get("DataType") or row["type"]
                row["desc"] = rec.get("Description") or ""
            else:
                row["label"] = row["label"] or rec.get("Label") or ""
                row["help"] = rec.get("InlineHelpText") or ""
    fields = [r for r in merged.values() if r["field_api"].endswith("__c")]
    missing = [f"{r['object_api']}.{r['field_api']}" for r in fields
               if r["_seen"] != {"FieldDefinition", "EntityParticle"}]
    if missing:
        print(f"warning: {len(missing)} fields came from only one of FieldDefinition and "
              f"EntityParticle (Help Text or Description may be missing), e.g. {missing[:3]}")
    for r in fields:
        r.pop("_seen")
        objects.setdefault(r["object_api"], {}).setdefault("label", r["object_api"])
    for o in objects.values():
        o.setdefault("setting", False)
        o.setdefault("protected", False)
    return {k: v for k, v in objects.items() if any(f["object_api"] == k for f in fields)}, fields, \
        "Tooling API query results: " + os.path.abspath(folder)


def order_objects(objects, config):
    staff = set(config.get("staff_objects", []))
    first = [o for o in config.get("object_order", []) if o in objects]

    def rank(api):
        info = objects[api]
        if api in staff or info.get("setting"):
            return 2
        if not api.endswith("__c"):
            return 1
        return 0

    labels = object_labels(objects, config)
    rest = sorted((o for o in objects if o not in first),
                  key=lambda o: (rank(o), labels[o].lower()))
    return first + rest


def object_labels(objects, config):
    """Object labels: the config's object_labels first, then the org's."""
    named = config.get("object_labels", {})
    return {o: named.get(o) or objects[o]["label"] for o in objects}


def group_of(api, info, config):
    groups = config.get("groups", {})
    if api in groups:
        return groups[api]
    if api in set(config.get("staff_objects", [])):
        return "Staff only (protected custom setting)"
    if info.get("setting"):
        return "Custom setting (protected)" if info.get("protected") else "Custom setting"
    if not api.endswith("__c"):
        return "Standard object"
    return ""


def write_xlsx(out, objects, fields, order, source, config):
    try:
        import openpyxl
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        sys.exit("writing .xlsx needs openpyxl: pip install openpyxl")
    book = openpyxl.Workbook()
    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="1F4E79")
    wrap = Alignment(wrap_text=True, vertical="top")
    product = config.get("product", "Package")
    today = datetime.date.today().isoformat()

    def header(ws, names, widths):
        ws.append(names)
        for i, width in enumerate(widths, start=1):
            cell = ws.cell(row=1, column=i)
            cell.font, cell.fill = head_font, head_fill
            ws.column_dimensions[get_column_letter(i)].width = width
        ws.freeze_panes = "A2"

    labels = object_labels(objects, config)
    rows = sorted(fields, key=lambda f: (order.index(f["object_api"]), f["label"].lower()))

    about = book.active
    about.title = "About"
    both = sum(1 for f in rows if f["help"] and f["desc"])
    only_h = sum(1 for f in rows if f["help"] and not f["desc"])
    only_d = sum(1 for f in rows if f["desc"] and not f["help"])
    lines = [
        [f"{product} Field Help Text and Description Inventory"],
        [f"Pulled {today} from {source}."],
        [f"{len(order)} objects, {len(rows)} custom fields: {both} with both texts, "
         f"{only_h} with Help Text only, {only_d} with a Description only, "
         f"{len(rows) - both - only_h - only_d} with neither."],
        [""],
        ["Columns on Fields"],
        ["A-D", "Object, Field Label, Field API Name, Type: from the org"],
        ["E, F", "Help Text and Description in the org on the day of the pull. Never draft into them."],
        ["G, H", "New Help Text and New Description: the drafts, to the field text standard"],
        ["I", "Notes: where each fact comes from (source sections, code read), open questions"],
        ["J", "Status (formula): which of E and F were filled"],
        ["K, L", "Group, Object API Name"],
        ["M", "Source Section (formula): the object's section in the source of truth, from By Object"],
        ["N", "Saved to Org: the date the new text was saved"],
        [""],
        ["The text goes to the org only when the owner asks: see the sf-field-text skill, references/saving.md."],
    ]
    for line in lines:
        about.append(line)
    about["A1"].font = Font(bold=True, size=14)
    about["A5"].font = Font(bold=True)
    about.column_dimensions["A"].width = 14
    about.column_dimensions["B"].width = 100

    by = book.create_sheet("By Object")
    header(by, ["Object", "Object API Name", "Group", "Fields", "Source Section", "Drafted", "Saved"],
           [34, 40, 30, 8, 18, 9, 8])
    for n, api in enumerate(order, start=2):
        by.append([labels[api], api, group_of(api, objects[api], config),
                   f'=COUNTIF(Fields!L:L,B{n})', "",
                   f'=COUNTIFS(Fields!L:L,B{n},Fields!G:G,"<>")',
                   f'=COUNTIFS(Fields!L:L,B{n},Fields!N:N,"<>")'])
    by.auto_filter.ref = f"A1:G{len(order) + 1}"

    ws = book.create_sheet("Fields")
    header(ws, ftlib.COLUMNS, [24, 28, 36, 18, 45, 45, 45, 55, 40, 16, 20, 34, 12, 12])
    for n, f in enumerate(rows, start=2):
        api = f["object_api"]
        ws.append([labels[api], f["label"], f["field_api"], f["type"], f["help"], f["desc"],
                   "", "", "",
                   f'=IF(AND(E{n}<>"",F{n}<>""),"Both",IF(E{n}<>"","Help Text only",'
                   f'IF(F{n}<>"","Description only","Neither")))',
                   group_of(api, objects[api], config), api,
                   f"=IFERROR(VLOOKUP(L{n},'By Object'!B:E,4,FALSE),\"\")", ""])
        for col in "EFGHI":
            ws[f"{col}{n}"].alignment = wrap
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:N{len(rows) + 1}"

    src = book.create_sheet("Sources")
    header(src, ["Date", "Source", "Notes"], [12, 70, 60])
    src.append([today, source, "Columns A to F of Fields"])
    book.save(out)


def write_csv(out, objects, fields, order, config):
    labels = object_labels(objects, config)
    rows = sorted(fields, key=lambda f: (order.index(f["object_api"]), f["label"].lower()))
    with open(out, "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(ftlib.COLUMNS)
        for f in rows:
            api = f["object_api"]
            status = ("Both" if f["help"] and f["desc"] else "Help Text only" if f["help"]
                      else "Description only" if f["desc"] else "Neither")
            w.writerow([labels[api], f["label"], f["field_api"], f["type"], f["help"],
                        f["desc"], "", "", "", status, group_of(api, objects[api], config), api, "", ""])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--project", help="source-format project holding the package's objects")
    src.add_argument("--tooling", help="folder of saved Tooling API query results")
    p.add_argument("--config", help="field-text-config.json (namespace, product, staff objects, order)")
    p.add_argument("--out", required=True, help="the workbook to write (.xlsx, or .csv for Fields only)")
    args = p.parse_args()
    config = ftlib.load_config(args.config)
    if os.path.exists(args.out):
        sys.exit(f"{args.out} exists; choose a new name (the inventory is never overwritten)")
    if args.project:
        objects, fields, source = from_project(args.project, config)
    else:
        objects, fields, source = from_tooling(args.tooling, config)
    if not fields:
        sys.exit("no custom fields found")
    order = order_objects(objects, config)
    if args.out.lower().endswith(".csv"):
        write_csv(args.out, objects, fields, order, config)
    else:
        write_xlsx(args.out, objects, fields, order, source, config)
    both = sum(1 for f in fields if f["help"] and f["desc"])
    neither = sum(1 for f in fields if not f["help"] and not f["desc"])
    print(f"{args.out}: {len(order)} objects, {len(fields)} fields "
          f"({both} with both texts, {neither} with neither)")


if __name__ == "__main__":
    main()
