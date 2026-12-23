---
name: sf-field-text
description: "Write, check and save the Help Text and Description of every custom field in a Salesforce managed package, to a house standard, from an inventory of all the package's fields. Adopts a field text standard from a ready template (two readers, voice, square-bracketed buttons, what stays out, staff-only protected custom settings, patterns by field type, word list), pulls the inventory from the package source or the Tooling API into an Excel workbook (Google Sheet optional), drafts object by object from a source of truth and the code, checks drafts with a script, and saves through a validated Metadata API deploy or the Tooling API, proving every saved field afterwards. Keeps field text true when code changes. Use for 'field help text', 'field descriptions', 'inline help', 'document our fields', 'help text audit', 'review field descriptions', 'fill in missing help text', 'field text standard', 'update help text in the packaging org', or when a change adds a field or changes what one does. Explains why the Description must carry the Help Text's message: package upgrades don't change Help Text in subscriber orgs."
---

# Salesforce Managed Package: Field Help Text and Descriptions

Get every custom field in a managed package a Help Text and a Description
that are correct, consistent and useful, and keep them that way.

Two facts shape the whole method:

- **Two fields, two readers.** Help Text is the hover text a user sees on a
  record page; the Description is seen only by admins in Setup.
- **Upgrades treat them differently.** On a packaged custom field, the
  subscriber can edit the Help Text, so a package upgrade never changes the
  Help Text an org already has: only new installs get the developer's new
  Help Text. The Description is developer-only, so every upgrade brings the
  new one (Salesforce, *Components Available in Second-Generation Managed
  Packages*, Custom Field). In most customer orgs, the Description is the
  text that stays current. So every Description carries its Help Text's
  message, then explains how the field works.

## Before You Begin

1. **Find how to reach the org.** A Salesforce MCP connector
   (`mcp__salesforce-*__tooling_execute` and similar), or the Salesforce CLI
   (`sf`). If several orgs are connected, ask which one holds the package's
   source of record: the packaging org (1GP), or the repo (2GP).
2. **Ask for the namespace prefix**, the product name, and the vendor name
   the text should use ("Set by <vendor>").
3. **Ask what the source of truth is**: a product reference document, a
   help site, or the code. Every fact in a field's text must come from it,
   or from reading the code.
4. **Check Python 3 and openpyxl** (`pip install openpyxl`) for the
   scripts. Run them with `python3 -I`.
5. **Ask where the work lives**: a folder for the standard, the config, the
   workbook and the change folders. If a standard or inventory already
   exists there, continue from it instead of starting over.

## Phase 1: Adopt a standard

1. Copy `templates/field-text-standard.md` into the project folder as
   `<Product> Field Help Text and Description Standard.md`, and
   `templates/field-text-config.json` as `field-text-config.json`.
2. Work through each part marked **Adapt** with the owner: product, vendor
   and namespace; object and status names; screens and buttons as they
   appear on screen; protected custom settings and whether their fields are
   written for staff (4.6); staff-only settings never to mention (4.4); the
   word list; the serial comma.
3. Fill the config to match: `namespace`, `product`, `vendor`,
   `staff_objects`, `hidden_settings`, `staff_only_terms`, `word_list` and
   the rest (each key is explained in the template's `_`-prefixed lines).
4. The standard wins over this skill wherever they differ. When the owner
   changes the standard, change the config with it and recheck every draft
   (Phase 4).

## Phase 2: Build the inventory

Follow `references/inventory.md`: from the package source or a retrieve
(`--project`), or from four Tooling API queries (`--tooling`), then

```bash
python3 -I scripts/build_inventory.py --project <folder> --config field-text-config.json --out "<Product> Field Inventory.xlsx"
```

Report the counts the script prints (fields with both texts, with neither).
Fill By Object's Source Section for each object with the owner. Columns E
and F hold the text on the day of the pull and are never drafted into.

## Phase 3: Draft, one object at a time

1. **Pick the next object** with the owner: the objects users touch most
   first. Draft every field of one object before the next.
2. **Read the facts**: the object's section in the source of truth, and
   each field's row.
3. **Find what reads and writes each field.** Search the package code
   (Apex, triggers, Flows, validation rules, formulas, Lightning components,
   Visualforce) for the field name, without regard to case and with and
   without the namespace prefix. Write what the field does today, not what
   its label or old text says.
4. **Draft New Help Text (G), then New Description (H)**, to the standard:
   H starts with G's message in third person, then how it works. Use the
   pattern for the field's type (standard section 5).
5. **Leave out what isn't confirmed** and what is internal. Put it in
   Notes instead.
6. **Write Notes (I)**: the source-of-truth section, the code read and
   when, why the old text was wrong, open questions. For protected custom
   settings written for staff, start with "Protected (staff only)."
7. **Keep siblings the same.** A field that exists on several objects reads
   the same on each, with only the object name changed.
8. **Check the batch** (Phase 4), fix what it finds, then write the drafts
   to the workbook and read them back.
9. **A fact the source of truth lacks:** tell the owner, and add it there if
   that is how they work.
10. **Report** the object, the number of fields drafted, facts found that
   the source of truth lacked, and open questions.

## Phase 4: Check

```bash
python3 -I scripts/check_field_text.py --config field-text-config.json "<Product> Field Inventory.xlsx" --object "<Object>"
```

- **rule** flags break the standard unless the text is a quoted message or
  another case the standard allows. Fix them or say why each stays.
- **look** flags are often fine. Read each one: a Help Text sentence the
  Description doesn't carry, "you" in a Description, an over-length aim,
  a word-list term that may be a real field label.
- The script can't check facts, sibling consistency or tone. Read every
  draft once more against the checklist in the standard's section 9.
- Field files (`--fields <folder>`) are checked the same way; pass the
  inventory too, so record and field names come from every label.

## Phase 5: Review

The owner reviews in the workbook. Changes they ask for go into G, H and I;
recheck after each round. A rule they set during review goes into the
standard and the config, then every draft is rechecked against it.

## Phase 6: Save (only when the owner asks)

Follow `references/saving.md`. In short:

- **Many fields: a Metadata API deploy.** `make_after.py manifest` →
  retrieve → `check` (the org still holds what the inventory says) →
  `build` (BEFORE, AFTER and diff per field; only the two texts change) →
  validate with `--dry-run` → deploy → retrieve again → `verify`.
- **A few fields: the Tooling API.** Read each field, `tooling_patch.py`
  builds the PATCH bodies with every empty value removed, send in batches of
  up to 25 that halt on the first error, read back.
- **2GP:** the AFTER files are the change to the repo's field files; the
  next package version carries them.
- **Afterwards:** date column N, keep the change folder with a CHANGES.md,
  and say what reaches customers: the Description with the next version they
  install, the Help Text only on new installs.

## When a change touches a field

Field text says what a field does, so a code change that alters what a
field does makes its text untrue. On every change to the package:

1. **List the touched fields**: fields the change adds; fields whose
   filling, defaulting, validating, clearing or recalculating changes; a
   changed formula, picklist, default, length or type; a change to how a
   screen shows or edits the field; and fields whose text names a message,
   button, status or behavior the change alters, even when the code is
   elsewhere. Search the drafts and the current text (G, H, E, F) for the
   names the change touches.
2. **Read the text in the org** for each and compare it with what the field
   will do after the change.
3. **Redraft what will be untrue**, to the standard, in the same change
   folder as the code: BEFORE from the org, AFTER changing only the two
   texts (`make_after.py build`), checked with `--fields`.
4. **Record it** in the change's notes: each touched field, "still true" or
   its old and new text.
5. **Update the inventory when the change is saved**, not before: the
   inventory says what the org holds.

A new field gets both texts from the start, never left blank.

## Rules that hold throughout

- Never invent a fact. Every statement comes from the source of truth or
  the code, and the Notes say which.
- Nothing internal in customer-facing text: no class names, formula text,
  ticket numbers, plans or staff-only settings. Descriptions are read by
  every customer's admins.
- Never draft into columns E and F, and never overwrite an inventory: a
  re-pull is a new workbook.
- Never save to an org, or change the repo, without the owner asking.
- Never save a field whose org text differs from what the inventory or the
  last save says it holds; find out why first.

## Output

- The adopted standard and config, in the project folder.
- The inventory workbook, with drafts, Notes and Saved to Org dates.
- For each save, a change folder: BEFORE, AFTER and diff per field,
  `changed-fields.csv`, the check and verify output, and a CHANGES.md.
- A short report after each phase: counts, what was found, what is open.

## Scripts

| Script | What it does |
| --- | --- |
| `scripts/build_inventory.py` | Builds the inventory workbook from the package source or saved Tooling API results |
| `scripts/check_field_text.py` | Checks drafts (workbook) and field files against the standard's mechanical rules |
| `scripts/make_after.py` | Metadata API route: manifest, check, build BEFORE/AFTER/diff and deploy project, verify the read-back |
| `scripts/tooling_patch.py` | Tooling API route: PATCH bodies and batches from saved field definitions |
| `scripts/ftlib.py` | Shared helpers |

## Related Skills

- **sf-message-catalog** and **sf-message-grammar-audit**: the same care for
  the package's user-facing messages. Field text often quotes those
  messages; keep the two in step.
