# The field inventory

One row for every custom field in the package, with the text it has now and
the drafts. It is the working copy of the review: drafts are written here,
checked here, reviewed here, and saved to the org from here.

## The workbook

`scripts/build_inventory.py` writes an .xlsx with four sheets:

| Sheet | What it holds |
| --- | --- |
| About | The pull's date and source, counts, and what each column is for |
| By Object | One row per object: label, API name, Group, Source Section (fill it in: where the source of truth covers the object), and counts of fields, drafted rows and saved rows (formulas) |
| Fields | One row per field, columns A to N below |
| Sources | Each pull or re-pull: date, source, what it filled |

| Col | Header | What it holds |
| --- | --- | --- |
| A–D | Object, Field Label, Field API Name, Type | From the org |
| E, F | Help Text, Description | The text on the day of the pull. **Never draft into them**: they are the "before" |
| G, H | New Help Text, New Description | The drafts |
| I | Notes | Where each fact comes from: the source-of-truth section, the code read and when, why the old text was wrong, open questions. Internal detail belongs here, never in G or H |
| J | Status | Formula: Both, Help Text only, Description only or Neither, for E and F |
| K | Group | Custom setting, protected custom setting, standard object, or your own grouping |
| L | Object API Name | With the namespace prefix |
| M | Source Section | Formula: the object's Source Section from By Object |
| N | Saved to Org | The date the row's new text was saved |

The scripts find columns by these headers, so added columns are fine. Keep
the header text as it is.

Order: objects in the config's `object_order`, then custom objects, standard
objects and custom settings, each by label; fields by label.

**Writing drafts into the .xlsx:** with openpyxl, or by the user in Excel.
Close the file in Excel before a script writes to it. openpyxl keeps the
formulas; Excel and LibreOffice compute them on open.

**A Google Sheet instead:** when the user wants one and a Google Sheets
connector is available, create a Sheet with the same four tabs and headers,
and copy the rows in. Write drafts one cell at a time and read each range
back: a filter on the tab can make a range write skip hidden rows. To check
drafts, save the Fields values (A:N, header row included) as a .json file
and pass it to the checker.

## Pulling the inventory

Pull from the org that holds the package's source of record: the packaging
org for a first-generation (1GP) package; for a second-generation (2GP)
package, the package source in version control.

### From the package source (2GP, or a retrieve from the packaging org)

```bash
python3 -I scripts/build_inventory.py --project <project folder> --config field-text-config.json --out "<Product> Field Inventory.xlsx"
```

It reads every `objects/<Object>/fields/*.field-meta.xml` custom field and
the object's `<Object>.object-meta.xml` (label; custom setting; protected).
In a packaging org and in 2GP source, the package's own names have no
namespace prefix; the script adds the config's `namespace` to the API name
columns, so they read as subscribers see them.

To retrieve from a 1GP packaging org with the Salesforce CLI, in an empty
project (`sf project generate --name retrieve`): retrieve each custom object
and custom setting whole (`sf project retrieve start --metadata
CustomObject:<Object> --target-org <alias>`) and the package's fields on
standard objects one by one (`CustomField:Account.<Field>`). Query T1 below
lists both.

### From the Tooling API (no CLI needed)

Run these through a Salesforce MCP connector or `sf data query
--use-tooling-api --json`, and save each result as a .json file in one
folder. They were checked against a packaging org in December 2026.

**T1: the objects that hold the package's fields**

```sql
SELECT TableEnumOrId, COUNT(Id) FROM CustomField
WHERE NamespacePrefix = '<ns>' GROUP BY TableEnumOrId
```

Standard objects come back by name (`Account`); custom objects and custom
settings by Id.

**T2: names, labels and custom settings**

```sql
SELECT DurableId, QualifiedApiName, Label, IsCustomSetting
FROM EntityDefinition WHERE NamespacePrefix = '<ns>'
```

`DurableId` is the first 15 characters of T1's Id. Leave out `…__ChangeEvent`
objects: they repeat the fields.

**T3 and T4: every field of one object** (run both for each object in T1)

```sql
SELECT EntityDefinition.QualifiedApiName, EntityDefinition.Label,
       QualifiedApiName, Label, DataType, Description
FROM FieldDefinition
WHERE EntityDefinition.QualifiedApiName = '<Object>' AND NamespacePrefix = '<ns>'

SELECT EntityDefinition.QualifiedApiName, QualifiedApiName, Label, InlineHelpText
FROM EntityParticle
WHERE EntityDefinition.QualifiedApiName = '<Object>' AND NamespacePrefix = '<ns>'
```

Then:

```bash
python3 -I scripts/build_inventory.py --tooling <folder> --config field-text-config.json --out "<Product> Field Inventory.xlsx"
```

Why these objects:

- `FieldDefinition` and `EntityParticle` return a whole object's fields in
  one query, but only with a filter on the object; without one the API
  answers "a filter on a reified column is required".
- `CustomField` with `Metadata` returns the full definition but only one
  record per query (Salesforce, Tooling API *SOQL Operation Limitations*),
  so it suits reading a few fields, not an inventory.
- `EntityParticle`'s describe gives `InlineHelpText` a length of 150, yet
  longer Help Text came back whole in testing. The Metadata API save route
  compares against a fresh retrieve, not against this pull, so a cut text
  here can't reach the org.

## Re-pulling

A re-pull goes in a new workbook (the script won't overwrite one). Compare
its E and F with the old workbook's to see what changed in the org, and
carry the drafts across by Field API Name. Record it on Sources.
