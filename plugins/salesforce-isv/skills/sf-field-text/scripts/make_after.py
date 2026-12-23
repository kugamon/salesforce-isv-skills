#!/usr/bin/env python3
"""Build and verify a Metadata API save of field Help Text and Descriptions.

The route for many fields at once (references/saving.md). Four steps:

  manifest  Write a package.xml that lists the inventory's fields, to
            retrieve them (sf project retrieve start --manifest).
  check     Compare the retrieved files with what the org should hold now
            (columns E and F of the inventory, or the AFTER files of the last
            save). Exit 2 if any field differs: someone changed it since.
  build     For every row whose New Help Text and New Description differ
            from the retrieved file, write BEFORE (the retrieved file, byte
            for byte), AFTER (the same file with only <description> and
            <inlineHelpText> replaced or added) and a .diff into the change
            folder, prove nothing else differs, and fill a deploy project
            with the AFTER files and a package.xml.
  verify    After the deploy and a second retrieve, compare every read-back
            file with its AFTER file, and its text with the inventory.

    python3 -I make_after.py manifest --inventory inv.xlsx --config cfg.json --out retrieve/package.xml
    python3 -I make_after.py check    --inventory inv.xlsx --config cfg.json --project retrieve
    python3 -I make_after.py build    --inventory inv.xlsx --config cfg.json --project retrieve --change changes/2027-01-10-field-text --deploy deploy
    python3 -I make_after.py verify   --inventory inv.xlsx --config cfg.json --project readback --change changes/2027-01-10-field-text

Rows are built only when both New Help Text and New Description are filled:
a blank draft never blanks a field. Rows over 510 or 1,000 characters stop
the build. File and folder names follow the org you retrieve from: in a
packaging org the package's own names have no namespace prefix, and the
script finds either form.
"""

import argparse
import csv
import difflib
import json
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftlib  # noqa: E402

TOP = re.compile(r"^    <([A-Za-z]+)>", re.M)


def esc(text):
    """The escaping the Metadata API and the Salesforce CLI write in
    field-meta.xml files, so a read-back can match byte for byte."""
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&apos;"))


def set_element(raw, tag, value):
    """Replace the top-level <tag>'s text, or add the element where the
    source format puts it: the elements after fullName are in alphabetical
    order."""
    pattern = re.compile(r"^    <%s>.*?</%s>\n" % (tag, tag), re.M | re.S)
    found = pattern.findall(raw)
    new = "    <%s>%s</%s>\n" % (tag, esc(value), tag)
    if len(found) > 1:
        raise SystemExit("two <%s> elements" % tag)
    if found:
        return pattern.sub(lambda m: new, raw, count=1)
    for m in TOP.finditer(raw):
        if m.group(1) != "fullName" and m.group(1) > tag:
            return raw[:m.start()] + new + raw[m.start():]
    i = raw.index("</CustomField>")
    return raw[:i] + new + raw[i:]


def texts(path):
    root = ET.parse(path).getroot()
    return ftlib.element_text(root, "inlineHelpText"), ftlib.element_text(root, "description")


def other_elements(path):
    root = ET.parse(path).getroot()
    skip = {ftlib.MD + "description", ftlib.MD + "inlineHelpText"}
    return [ET.tostring(c) for c in root if c.tag not in skip]


def rows_of(inventory, config):
    out = []
    for r in ftlib.read_inventory(inventory):
        obj, field = r.get("Object API Name", ""), r.get("Field API Name", "")
        if not obj or not field:
            continue
        r["_obj"], r["_field"] = ftlib.strip_ns(obj, config), ftlib.strip_ns(field, config)
        out.append(r)
    return out


def find_file(project, r, config):
    """The retrieved file, under the packaging org's names or the full ones."""
    for obj, field in ((r["_obj"], r["_field"]), (r["Object API Name"], r["Field API Name"])):
        path = ftlib.source_field_path(project, obj, field)
        if os.path.exists(path):
            return path, obj, field
    return None, r["_obj"], r["_field"]


def api_version(project, given):
    if given:
        return given
    try:
        with open(os.path.join(project or ".", "sfdx-project.json"), encoding="utf-8") as handle:
            return json.load(handle).get("sourceApiVersion") or "62.0"
    except (OSError, ValueError):
        return "62.0"


def package_xml(members, version):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<Package xmlns="http://soap.sforce.com/2006/04/metadata">', "    <types>"]
    lines += ["        <members>%s</members>" % m for m in sorted(members)]
    lines += ["        <name>CustomField</name>", "    </types>",
              "    <version>%s</version>" % version, "</Package>", ""]
    return "\n".join(lines)


def cmd_manifest(args, config):
    rows = rows_of(args.inventory, config)
    members = [(r["Object API Name"] + "." + r["Field API Name"]) if args.keep_namespace
               else (r["_obj"] + "." + r["_field"]) for r in rows]
    if len(set(members)) != len(members):
        sys.exit("the inventory lists a field twice")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(package_xml(members, api_version(None, args.api_version)))
    print(f"{args.out}: {len(members)} fields")
    return 0


def expected_now(r, against):
    """What the org should hold: the AFTER file of the last save if there is
    one in the --against folder, else columns E and F."""
    if against:
        for obj in (r["_obj"], r["Object API Name"]):
            for field in (r["_field"], r["Field API Name"]):
                p = os.path.join(against, obj, f"{obj}.{field}.AFTER.field-meta.xml")
                if os.path.exists(p):
                    return texts(p) + ("AFTER file of " + os.path.basename(os.path.normpath(against)),)
    return r.get("Help Text", ""), r.get("Description", ""), "columns E and F"


def cmd_check(args, config, quiet=False):
    rows = rows_of(args.inventory, config)
    bad, same = [], 0
    for r in rows:
        path, _o, _f = find_file(args.project, r, config)
        if not path:
            bad.append((r["_row"], r["Object API Name"], r["Field API Name"], "not in the retrieve"))
            continue
        h, d = texts(path)
        eh, ed, source = expected_now(r, args.against)
        if ftlib.norm(h) == ftlib.norm(eh) and ftlib.norm(d) == ftlib.norm(ed):
            same += 1
        else:
            which = [n for n, ok in (("Help Text", ftlib.norm(h) == ftlib.norm(eh)),
                                     ("Description", ftlib.norm(d) == ftlib.norm(ed))) if not ok]
            bad.append((r["_row"], r["Object API Name"], r["Field API Name"],
                        " and ".join(which) + " differ from " + source))
    if not quiet or bad:
        print(f"fields checked: {len(rows)} | as expected: {same} | different or missing: {len(bad)}")
        for b in bad[:50]:
            print("  row %s %s.%s: %s" % b)
    return 2 if bad else 0


def cmd_build(args, config):
    if cmd_check(args, config, quiet=True):
        sys.exit("stopped: the org doesn't hold what the inventory says it should (run check)")
    rows = rows_of(args.inventory, config)
    for d in (args.change, args.deploy):
        if os.path.exists(d) and os.listdir(d):
            sys.exit(f"{d} isn't empty; use a new folder")
    over = [r["_row"] for r in rows
            if len(r.get("New Help Text", "")) > ftlib.HELP_LIMIT
            or len(r.get("New Description", "")) > ftlib.DESC_LIMIT]
    if over:
        sys.exit(f"stopped, nothing written: rows over {ftlib.HELP_LIMIT} or {ftlib.DESC_LIMIT} characters: {over}")
    os.makedirs(args.change, exist_ok=True)
    problems, changed, skipped = [], [], 0
    for r in rows:
        g, h = r.get("New Help Text", ""), r.get("New Description", "")
        if not g and not h:
            continue
        if not g or not h:
            print(f"  row {r['_row']}: only one of New Help Text and New Description is filled; left out")
            skipped += 1
            continue
        path, obj, field = find_file(args.project, r, config)
        old_h, old_d = texts(path)
        if ftlib.norm(old_h) == ftlib.norm(g) and ftlib.norm(old_d) == ftlib.norm(h):
            continue
        raw = open(path, encoding="utf-8").read()
        names = [n for n in TOP.findall(raw) if n != "fullName"]
        if names != sorted(names):
            problems.append((r["_row"], "elements not in alphabetical order; check the AFTER file by hand"))
        after = set_element(set_element(raw, "description", h), "inlineHelpText", g)
        folder = os.path.join(args.change, obj)
        os.makedirs(folder, exist_ok=True)
        base = os.path.join(folder, f"{obj}.{field}")
        shutil.copyfile(path, base + ".BEFORE.field-meta.xml")
        with open(base + ".AFTER.field-meta.xml", "w", encoding="utf-8", newline="") as handle:
            handle.write(after)
        with open(base + ".diff", "w", encoding="utf-8") as handle:
            handle.writelines(difflib.unified_diff(
                raw.splitlines(True), after.splitlines(True),
                f"{obj}.{field}.BEFORE.field-meta.xml", f"{obj}.{field}.AFTER.field-meta.xml"))
        if other_elements(base + ".BEFORE.field-meta.xml") != other_elements(base + ".AFTER.field-meta.xml"):
            problems.append((r["_row"], "an element other than the two texts differs"))
        if texts(base + ".AFTER.field-meta.xml") != (g, h):
            problems.append((r["_row"], "the AFTER text isn't the inventory's"))
        target = os.path.join(args.deploy, "force-app", "main", "default", "objects", obj, "fields")
        os.makedirs(target, exist_ok=True)
        shutil.copyfile(base + ".AFTER.field-meta.xml", os.path.join(target, field + ".field-meta.xml"))
        changed.append({"row": r["_row"], "member": f"{obj}.{field}",
                        "help": ftlib.norm(old_h) != ftlib.norm(g), "desc": ftlib.norm(old_d) != ftlib.norm(h)})
    version = api_version(args.project, args.api_version)
    if changed:
        with open(os.path.join(args.deploy, "package.xml"), "w", encoding="utf-8") as handle:
            handle.write(package_xml([c["member"] for c in changed], version))
        with open(os.path.join(args.deploy, "sfdx-project.json"), "w", encoding="utf-8") as handle:
            json.dump({"packageDirectories": [{"path": "force-app", "default": True}],
                       "sourceApiVersion": version}, handle, indent=2)
    with open(os.path.join(args.change, "changed-fields.csv"), "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["Inventory row", "Field", "Help Text changed", "Description changed"])
        for c in changed:
            w.writerow([c["row"], c["member"], "yes" if c["help"] else "no", "yes" if c["desc"] else "no"])
    with open(os.path.join(args.change, "deploy-rows.json"), "w", encoding="utf-8") as handle:
        json.dump([c["row"] for c in changed], handle)
    print(f"to save: {len(changed)} fields (Help Text changes {sum(c['help'] for c in changed)}, "
          f"Description changes {sum(c['desc'] for c in changed)}) | left out: {skipped}")
    print("problems:", problems or "none")
    return 1 if problems else 0


def cmd_verify(args, config):
    rows = {r["_row"]: r for r in rows_of(args.inventory, config)}
    wanted = json.load(open(os.path.join(args.change, "deploy-rows.json"), encoding="utf-8"))
    identical, text_only, wrong = 0, 0, []
    for n in wanted:
        r = rows[n]
        back, obj, field = find_file(args.project, r, config)
        after = os.path.join(args.change, obj, f"{obj}.{field}.AFTER.field-meta.xml")
        if not back:
            wrong.append((n, r["Field API Name"], "not read back"))
            continue
        if open(after, "rb").read() == open(back, "rb").read():
            identical += 1
        elif texts(back) == (r["New Help Text"], r["New Description"]) and \
                other_elements(back) == other_elements(after):
            text_only += 1
        else:
            wrong.append((n, r["Field API Name"], "text or another element differs"))
    print(f"saved fields read back: {len(wanted)} | identical to AFTER: {identical} | "
          f"same text and elements, different bytes: {text_only} | wrong: {len(wrong)}")
    for w in wrong[:50]:
        print("  row %s %s: %s" % w)
    return 1 if wrong else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("manifest", "check", "build", "verify"):
        s = sub.add_parser(name)
        s.add_argument("--inventory", required=True)
        s.add_argument("--config")
        s.add_argument("--api-version", help="for package.xml; default: sfdx-project.json's sourceApiVersion, else 62.0")
        if name == "manifest":
            s.add_argument("--out", required=True)
            s.add_argument("--keep-namespace", action="store_true",
                           help="list names with the namespace prefix (any org but the packaging org)")
        else:
            s.add_argument("--project", required=True, help="the retrieved (or read-back) project")
        if name in ("check", "build"):
            s.add_argument("--against", help="change folder of the last save: compare with its AFTER files")
        if name in ("build", "verify"):
            s.add_argument("--change", required=True, help="the change folder for BEFORE, AFTER and diffs")
        if name == "build":
            s.add_argument("--deploy", required=True, help="an empty folder for the deploy project")
    args = p.parse_args()
    config = ftlib.load_config(args.config)
    return {"manifest": cmd_manifest, "check": cmd_check, "build": cmd_build,
            "verify": cmd_verify}[args.cmd](args, config)


if __name__ == "__main__":
    sys.exit(main())
