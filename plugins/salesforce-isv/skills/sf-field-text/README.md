# sf-field-text

A Claude skill that gives every custom field in a Salesforce managed package a Help Text and a Description that are correct, consistent and useful, saves them safely, and keeps them true as the code changes.

## What It Does

The skill runs the whole job, from a blank page to text in the org:

1. **Adopts a standard.** A ready field text standard to copy and adapt: two fields for two readers, voice, capitals, buttons and screens in square brackets, what stays out of customer-facing text, field-before-record phrasing, staff-voice text for protected custom settings, patterns by field type, a word list, a checklist and worked examples.
2. **Builds an inventory.** One row for every custom field in the package, pulled from the package source or the Tooling API into an Excel workbook (or a Google Sheet), with the text in the org today kept as the "before".
3. **Drafts object by object.** Every fact from your source of truth or the code, with Notes saying where each fact came from.
4. **Checks the drafts.** A script screens every draft against the standard's mechanical rules, driven by your own config (namespace, word list, staff-only settings).
5. **Saves when you ask.** Through a validated Metadata API deploy for many fields, or the Tooling API for a few. Only the two texts change, and every saved field is proved against the org afterwards.
6. **Keeps it true.** Any change that alters what a field does redrafts that field's text in the same change.

### Why the Description matters most

On a packaged custom field, the subscriber can edit the Help Text, so a package upgrade never changes the Help Text an org already has: only new installs get your new Help Text. The Description is developer-only, so every upgrade delivers it ([Salesforce: Components Available in Second-Generation Managed Packages](https://developer.salesforce.com/docs/atlas.en-us.pkg2_dev.meta/pkg2_dev/packaging_packageable_components.htm), Custom Field). In most customer orgs, the Description is the text that stays current. The standard therefore has every Description carry its Help Text's message, then explain how the field works.

## Who It's For

**Salesforce ISV teams** who want their package's fields to explain themselves: before a security review or a major release, when inheriting a package with years of inconsistent field text, or as a standing rule for every new field.

The output is customer-facing: the Descriptions ship to every subscriber with your next package version.

## Requirements

- **Claude Desktop (Cowork mode)** or **Claude Code**
- A **Salesforce MCP connector** to the packaging org (1GP) or a dev org, or the **Salesforce CLI** (`sf`); for 2GP, the package source in version control
- **Python 3** with **openpyxl** (`pip install openpyxl`) for the scripts
- Optional: a **Google Sheets connector**, to work in a Google Sheet instead of the Excel workbook

## Usage

Trigger the skill by asking Claude something like:

- "Write help text and descriptions for every field in our package"
- "Audit our managed package's field descriptions"
- "Fill in the missing help text on our custom fields"
- "Set up a field text standard for our app"
- "Check the field help text drafts against the standard"
- "Save the new help text to the packaging org"
- "Does this change make any field's help text wrong?"

Claude will ask you for:

1. Which Salesforce org (or repo) holds the package's source of record
2. The namespace prefix, product name and vendor name
3. Your source of truth for the facts (a reference document, help site, or the code)
4. Where the standard, workbook and change folders should live

## What's in the Folder

| Path | What it is |
| --- | --- |
| `SKILL.md` | The workflow: adopt, inventory, draft, check, review, save, keep true |
| `templates/field-text-standard.md` | The standard to copy and adapt, with worked examples |
| `templates/field-text-config.json` | The config the scripts read, with every key explained |
| `references/inventory.md` | The workbook's layout and the queries that fill it |
| `references/saving.md` | The save routes, what reaches subscribers, and what can stop a save |
| `scripts/build_inventory.py` | Builds the workbook from package source or Tooling API results |
| `scripts/check_field_text.py` | Checks drafts and field files against the standard |
| `scripts/make_after.py` | Metadata API route: manifest, check, BEFORE/AFTER build, verify |
| `scripts/tooling_patch.py` | Tooling API route: PATCH bodies and batches |

The templates use an invented package, *Example Billing*, so you can see every rule applied before you make it yours.

## Example Output

**A draft, before and after** (from the template's examples):

| | Before | After |
|---|---|---|
| Help Text | If checked, invoice will not be sent | When checked, this Invoice can't be sent and payment reminders stop. Uncheck it when the question is settled. |
| Description | If checked, invoice will not be sent. | Checked while an Invoice is disputed or under review: it can't be sent and payment reminders stop until the rep unchecks it, once the question is settled. While it is checked, [Send Invoice] is refused ("This Invoice is on hold.") and the daily reminder job skips the Invoice. It doesn't lock the Invoice: its lines can still be edited. A cloned Invoice doesn't copy it. |

**The checker on a first draft** (the invented package's six fields, with typical first-draft slips; five of the fifteen flags shown):

```
2 Invoice > Billing Contact [H] rule: record name run into a field name: "Invoice's Billing Contact"
3 Invoice > Date Sent [H] rule: "the system" or "the application" (name it: Example Billing) :: ...Set by the system the first time the Invoice is...
3 Invoice > Date Sent [H] rule: internal reference (ticket, question or document number) :: ...rst time the Invoice is sent (BILL-412)....
5 Invoice > On Hold [G] rule: "If checked" (use "When checked,") :: ...If checked, this Invoice can't be sent....
6 Payment Plan > Installments [H] rule: custom setting named: Gateway Settings :: ...s the balance; set the cap in Gateway Settings....

6 drafted fields checked.
  look    1  "button", "link" or "page" after brackets
  look    2  Help Text sentence not in the Description (the Description carries it)
  look    1  filler ("This field", "Used to", "functionality")
  look    1  no Notes (where the facts come from)
  rule    1  "Blank =", "Blank means" or "If Blank" (use "If blank,")
  rule    2  "If checked" (use "When checked,")
  rule    1  "e.g." or "Ex:" (use "for example")
  rule    1  "the system" or "the application" (name it: Example Billing)
  rule    1  Apex class name
  rule    1  custom setting named
  rule    1  internal reference (ticket, question or document number)
  rule    2  record name run into a field name
```

The staff-only setting's field names a job class without a flag: it is written for the vendor's staff (standard 4.6).

**A save**, from `make_after.py` on the reviewed drafts:

```
fields checked: 6 | as expected: 6 | different or missing: 0
to save: 6 fields (Help Text changes 6, Description changes 6) | left out: 0
problems: none
saved fields read back: 6 | identical to AFTER: 6 | same text and elements, different bytes: 0 | wrong: 0
```

The scripts were built from a review of about 1,400 custom fields in a quote-to-cash managed package, saved to its packaging org in one validated deploy.

## Related Skills

- **sf-message-catalog**: catalogs every user-facing message in the package. Field text often quotes those messages.
- **sf-message-grammar-audit**: audits those messages for grammar and consistency.

## License

MIT License. See the [LICENSE](../../LICENSE) at the plugin root for details.
