#!/usr/bin/env python3
"""Check drafted field text against the mechanical rules of the field text
standard (templates/field-text-standard.md).

Reads the drafts in the inventory (New Help Text and New Description, the
Fields sheet of the .xlsx, a .csv, or a saved Google Sheets values result
whose first row is the header), and/or field files: every
*.AFTER.field-meta.xml in a change folder and every
objects/<Object>/fields/*.field-meta.xml in a source-format project.

    python3 -I check_field_text.py --config field-text-config.json "Field Inventory.xlsx"
    python3 -I check_field_text.py --config field-text-config.json "Field Inventory.xlsx" --object "Invoice" --rules-only
    python3 -I check_field_text.py --config field-text-config.json --fields ./changes/2027-01-10-invoice-hold
    python3 -I check_field_text.py --config field-text-config.json "Field Inventory.xlsx" --fields ./changes/2027-01-10-invoice-hold

Pass the inventory with --fields so record and field names are known from
every label, not only the files'.

Each flag is "rule" (breaks a rule in the standard unless the text is a
quoted message or another case the standard allows) or "look" (often fine;
read it). Fields of the staff objects in the config (protected custom
settings written for the vendor's own staff) skip the class-name, API-name,
custom-setting and staff-only-term rules. The script is a screen, not a
verdict: facts, sibling fields reading the same and wording are checked by
reading. Exit code 1 when any "rule" flag is printed.

Every Description must carry the message of its Help Text, because a package
upgrade doesn't change Help Text in an org that already has the field. The
script compares each Help Text sentence's words with the Description's and
gives a "look" flag when fewer than half of them are there.
"""

import argparse
import collections
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftlib  # noqa: E402

HELP_AIM, DESC_AIM = 200, 600
CARRIED = 0.5
STOP_WORDS = set("""
a an the this that these those it its is are was were be been being of to in on
for from by with as at or and but not no if when then than so such can can't
cannot doesn't don't isn't aren't won't only also any each every all one two set
sets field value values shows show here there which who what where how
you your it's they them their there's into out up down off over under more most
less same other another both either neither do does did done has have had will
would should may might must just
""".split())

CLASS_SUFFIXES = ("Helper", "Handler", "Controller", "Batch", "Batcher", "Trigger",
                  "Test", "Tests", "Service", "Selector", "Scheduler", "Queueable",
                  "Job", "Utils?", "Wrapper", "Extension")

# Standard objects that field text often names as records (4.5), besides the
# package's own object labels from the inventory.
STANDARD_RECORDS = ("Account", "Contact", "Lead", "Opportunity", "Opportunity Product",
                    "Case", "Campaign", "Contract", "Order", "Order Product", "Quote",
                    "Quote Line Item", "Product", "Price Book", "Price Book Entry",
                    "Asset", "User", "Task", "Event")

# Rules the staff objects skip (standard 4.6).
STAFF_EXEMPT = {"Apex class name", "API name in Help Text", "custom setting named",
                "staff-only term"}


def builtin_checks(config):
    """(columns, severity, message, pattern) for every project."""
    vendor = config.get("vendor") or config.get("product") or "the product name"
    ns = re.escape(config.get("namespace", ""))
    api_pattern = (ns + r"__|__c\b") if ns else r"__c\b"
    suffixes = "|".join(CLASS_SUFFIXES)
    return [
        ("GH", "rule", "\"e.g.\" or \"Ex:\" (use \"for example\")", r"\be\.g\.|\bEx:"),
        ("GH", "rule", "\"If checked\" (use \"When checked,\")", r"\bIf checked\b"),
        ("GH", "rule", "\"Blank =\", \"Blank means\" or \"If Blank\" (use \"If blank,\")",
         r"\bBlank (=|means)|\bIf Blank\b"),
        ("GH", "rule", f"\"the system\" or \"the application\" (name it: {vendor})",
         r"\bthe (system|application)\b"),
        ("GH", "rule", "Apex class name", r"\b[A-Z][A-Za-z0-9]+(" + suffixes + r")\b"),
        ("GH", "rule", "date or year (write numbers over 999 with a comma: 2,000)", r"\b(19|20)\d\d\b"),
        ("GH", "rule", "double space", r"  "),
        ("GH", "rule", "space at the end of a line", r" \n| $"),
        ("G", "rule", "API name in Help Text", api_pattern),
        ("GH", "look", "\"button\", \"link\" or \"page\" after brackets", r"\] (button|link|page)\b"),
        ("G", "look", "\"user\" in Help Text (use \"you\")", r"\busers?\b"),
        ("H", "look", "\"you\" in a Description (third person: \"the rep\", \"the admin\")",
         r"\b[Yy]ou(rs?)?\b"),
        ("GH", "look", "filler (\"This field\", \"Used to\", \"functionality\")",
         r"\bThis field\b|\bUsed to\b|\bfunctionality\b"),
    ]


def project_checks(config):
    """The config's own word list, ticket patterns and staff-only terms."""
    checks = []
    for item in config.get("word_list", []):
        if item.get("avoid"):
            checks.append((item.get("in", "GH"), item.get("severity", "rule"),
                           f"word list: use \"{item.get('use', '?')}\"", item["avoid"]))
    for pattern in config.get("internal_reference_patterns", []):
        checks.append(("GH", "rule", "internal reference (ticket, question or document number)", pattern))
    terms = config.get("staff_only_terms", [])
    if terms:
        checks.append(("GH", "rule", "staff-only term",
                       "|".join(r"\b" + re.escape(t) + r"\b" for t in terms)))
    return checks


def outside_quotes(text):
    """The text with double-quoted passages (quoted messages) blanked out with
    "_", so positions line up and no double spaces appear."""
    return re.sub(r'"[^"]*"', lambda m: '"' + "_" * (len(m.group(0)) - 2) + '"', text)


def content_words(text, extra_stop):
    found = []
    for word in re.findall(r"[a-z0-9/]+", text.lower().replace("\u2019", "'")):
        if word in STOP_WORDS or word in extra_stop or len(word) < 2:
            continue
        for suffix in ("ing", "ed", "es", "s"):
            if len(word) > 4 and word.endswith(suffix):
                word = word[: -len(suffix)]
                break
        found.append(word)
    return found


def sentences(text):
    return [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z\["(])', text.strip()) if s.strip()]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("inventory", nargs="?", help="the inventory: .xlsx, .csv or saved Google Sheets values (.json)")
    p.add_argument("--config", help="field-text-config.json")
    p.add_argument("--fields", nargs="+", metavar="PATH", help="change folders, field files or a source project")
    p.add_argument("--object", help="only inventory rows whose Object or Object API Name is this")
    p.add_argument("--rules-only", action="store_true", help="hide \"look\" flags")
    p.add_argument("--csv", metavar="OUT", help="also write the flags to a CSV file")
    args = p.parse_args()
    if not args.inventory and not args.fields:
        p.error("give the inventory, --fields, or both")
    config = ftlib.load_config(args.config)
    help_limit = config.get("help_limit", ftlib.HELP_LIMIT)
    desc_limit = config.get("desc_limit", ftlib.DESC_LIMIT)
    help_aim = config.get("help_aim", HELP_AIM)
    desc_aim = config.get("desc_aim", DESC_AIM)
    staff_objects = set(config.get("staff_objects", []))
    prefix = ftlib.ns_prefix(config)

    rows = ftlib.read_inventory(args.inventory) if args.inventory else []
    if rows and "New Help Text" not in rows[0]:
        sys.exit("the inventory has no \"New Help Text\" column (headers: see ftlib.COLUMNS)")
    files = []
    if args.fields:
        files = [(path, ftlib.read_field_file(path)) for path in ftlib.field_files(args.fields)]
        if not files:
            p.error("no *.AFTER.field-meta.xml or objects/<Object>/fields/*.field-meta.xml found under --fields")

    labels = ({r.get("Field Label", "") for r in rows} | {f["label"] for _, f in files}
              | set(config.get("extra_labels", []))) - {""}
    records = ({r.get("Object", "") for r in rows} | set(config.get("record_names", []))
               | set(STANDARD_RECORDS)) - {""}
    owners = "|".join(re.escape(w) for w in sorted(records, key=len, reverse=True))
    # A field name is a run of capitalized words; a following "lines",
    # "records" or "rows" makes it a set of records, not a field.
    possessive = re.compile(r"\b(" + owners + r")'s ((?:[A-Z0-9][\w/&()-]*)(?: [A-Z0-9][\w/&()-]*)*)"
                            r"(?! (?:lines?|records?|rows?)\b)") if owners else None
    hidden = set(config.get("hidden_settings", []))
    for r in rows:
        if r.get("Group", "").startswith(("Staff only", "Custom setting (protected)")) and r.get("Object"):
            hidden.add(r["Object"])
    setting_re = re.compile("|".join(r"\b" + re.escape(s) + r"\b"
                                     for s in sorted(hidden, key=len, reverse=True))) if hidden else None
    # The vendor's own name says nothing about what a field does. (The
    # product name can hold record names, such as "Quote", so it stays.)
    extra_stop = {w.lower() for w in re.findall(r"[A-Za-z]+", config.get("vendor", ""))}
    checks = builtin_checks(config) + project_checks(config)

    flags = []

    def check(where, help_text, desc, notes, staff):
        def flag(col, severity, message, snippet="", detail=""):
            flags.append((severity, where, col, message, snippet, detail))

        if not help_text or not desc:
            flag("G" if not help_text else "H", "rule", "every field gets both Help Text and a Description")
        if notes is not None and not notes.strip():
            flag("I", "look", "no Notes (where the facts come from)")
        if len(help_text) > help_limit:
            flag("G", "rule", "over the limit", detail=f"{len(help_text)} of {help_limit} characters")
        elif len(help_text) > help_aim:
            flag("G", "look", f"over the {help_aim}-character aim", detail=str(len(help_text)))
        if len(desc) > desc_limit:
            flag("H", "rule", "over the limit", detail=f"{len(desc)} of {desc_limit} characters")
        elif len(desc) > desc_aim:
            flag("H", "look", f"over the {desc_aim}-character aim", detail=str(len(desc)))
        if "\n" in help_text:
            flag("G", "rule", "Help Text is one paragraph")
        if help_text and desc:
            desc_words = set(content_words(desc, extra_stop))
            for sentence in sentences(help_text):
                words = content_words(sentence, extra_stop)
                if len(words) < 2:
                    continue
                if sum(1 for w in words if w in desc_words) / len(words) < CARRIED:
                    flag("H", "look", "Help Text sentence not in the Description (the Description carries it)", sentence)
        for col, text in (("G", help_text), ("H", desc)):
            if not text:
                continue
            plain = outside_quotes(text)
            if not re.search(r'\.["\')\]]*$', text.rstrip()):
                flag(col, "rule", "doesn't end with a period")
            if re.search(r"\bPlease\b", plain):
                flag(col, "rule", "\"Please\" outside a quoted message")
            for cols, severity, message, pattern in checks:
                if col not in cols or (staff and message in STAFF_EXEMPT):
                    continue
                m = re.search(pattern, plain)
                if m:
                    flag(col, severity, message, text[max(0, m.start() - 30):m.end() + 30])
            if setting_re and not staff:
                m = setting_re.search(plain)
                if m:
                    flag(col, "rule", "custom setting named", text[max(0, m.start() - 30):m.end() + 30], m.group(0))
            if possessive:
                for m in possessive.finditer(plain):
                    field = m.group(2).strip().rstrip(".,;:)")
                    if field in labels:
                        flag(col, "rule", "record name run into a field name", detail=f"\"{m.group(1)}'s {field}\"")

    checked = 0
    for r in rows:
        if args.object and args.object not in (r.get("Object"), r.get("Object API Name")):
            continue
        new_help, new_desc = r.get("New Help Text", ""), r.get("New Description", "")
        if not new_help and not new_desc:
            continue
        checked += 1
        staff = (r.get("Object API Name", "") in staff_objects) or r.get("Group", "").startswith("Staff only")
        check(f"{r['_row']} {r.get('Object', '')} > {r.get('Field Label', '')}", new_help, new_desc,
              r.get("Notes", ""), staff)
    for path, f in files:
        checked += 1
        obj = f["object"]
        staff = obj in staff_objects or (prefix + obj) in staff_objects
        check(f"{obj} > {f['label']} ({os.path.basename(path)})", f["help"], f["desc"], None, staff)

    shown = [f for f in flags if not (args.rules_only and f[0] == "look")]
    for severity, where, col, message, snippet, detail in shown:
        line = f"{where} [{col}] {severity}: {message}" + (f": {detail}" if detail else "")
        if snippet:
            line += " :: ..." + snippet.replace("\n", " ") + "..."
        print(line)
    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as handle:
            w = csv.writer(handle)
            w.writerow(["Severity", "Where", "Column", "Message", "Text", "Detail"])
            w.writerows(shown)
    counts = collections.Counter((f[0], f[3]) for f in flags)
    print(f"\n{checked} drafted fields checked" + (f", {len(files)} of them from field files." if files else "."))
    for (severity, message), number in sorted(counts.items()):
        print(f"  {severity:4} {number:4}  {message}")
    return 1 if any(f[0] == "rule" for f in shown) else 0


if __name__ == "__main__":
    sys.exit(main())
