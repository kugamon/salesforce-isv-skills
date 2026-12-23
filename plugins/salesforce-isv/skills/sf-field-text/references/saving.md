# Saving field text to the org

Nothing is saved until the package owner asks. Reviewing drafts, checking
them and building the files are all safe; a deploy or an update is not.

## Where the text has to go

| Package | The source of record | What you change |
| --- | --- | --- |
| First-generation (1GP) | The packaging org | The fields in that org, by one of the routes below. The next package version uploaded from it carries them. |
| Second-generation (2GP) | The package source in version control | The `.field-meta.xml` files in the repo (route 1's `build`, with `--project` pointing at the repo). Commit them; deploy to a scratch or dev org to review; the next package version carries them. |

**What subscribers get.** The Description is a property only the package
developer can edit, so the next version a customer installs brings the new
Description. Help Text can be edited by both developer and subscriber, so an
upgrade leaves it as it was; only new installs get the new Help Text.
(Salesforce, *Components Available in Second-Generation Managed Packages*,
Custom Field: Description under "Only package developer can edit", Help Text
under "Both package developer and subscriber can edit". The first-generation
page says the same, and that developer changes to such properties reach
only new installs.) That is why every Description carries its Help Text's
message. If existing customers should have the new Help Text, say so in
release notes; their admins can paste it in.

## Route 1: Metadata API deploy (many fields)

Used to save about 1,400 fields in one deploy. All or nothing, validated
first, and every element proved unchanged except the two texts.

1. **Make an empty project** for the retrieve: `sf project generate --name
   retrieve`.
2. **List the fields and retrieve them.** `python3 -I scripts/make_after.py
   manifest --inventory <workbook> --config <config> --out
   retrieve/package.xml` (in any org but the packaging org, add
   `--keep-namespace`), then, in `retrieve/`: `sf project retrieve start
   --manifest package.xml --target-org <alias>`.
3. **Check the org holds what you expect.** `make_after.py check --project
   retrieve` compares each field with columns E and F, or, for fields saved
   before, with the AFTER files of that save (`--against <change folder>`).
   Any difference means someone changed the field since the pull: stop and
   find out why.
4. **Build.** `make_after.py build --project retrieve --change <change
   folder> --deploy deploy`. For each field whose drafts differ, it writes
   `<Object>.<Field>.BEFORE.field-meta.xml` (the retrieved file, byte for
   byte), `.AFTER.field-meta.xml` (only `<description>` and
   `<inlineHelpText>` replaced or added, in the order the source format
   uses, escaped as the org escapes them) and a `.diff`, and proves nothing
   else differs. It stops before writing anything if a draft is over 510 or
   1,000 characters, and leaves out a row with only one of the two drafts.
5. **Validate without saving.** From `deploy/`: `sf project deploy start
   --manifest package.xml --target-org <alias> --dry-run`. A field the
   validation refuses is taken out of the deploy and noted.
6. **Make sure nothing changed since the retrieve**, then deploy: the same
   command without `--dry-run`.
7. **Read back and compare.** Retrieve again into a new empty project, then
   `make_after.py verify --project <read-back> --change <change folder>`:
   every saved field must match its AFTER file, byte for byte or in text and
   every other element.
8. **Record it.** Date column N on the saved rows and read them back. Keep
   the change folder with a CHANGES.md: who asked and when, the deploy id,
   how many fields changed, what was refused and why, and what was checked.

## Route 2: Tooling API (a few fields)

1. Find each field's Id: `SELECT Id, DeveloperName, TableEnumOrId FROM
   CustomField WHERE NamespacePrefix = '<ns>' AND DeveloperName =
   '<Field name without prefix or __c>'`.
2. Read each one, `GET tooling/sobjects/CustomField/<Id>`, and save the
   result as a .json file in one folder. This is the BEFORE.
3. `python3 -I scripts/tooling_patch.py --inventory <workbook> --config
   <config> --get <folder> --out <folder> --api-version <version>` writes
   each PATCH body (the whole `Metadata` with only `inlineHelpText` and
   `description` changed, every empty value removed at every level) and
   `composite/batch` bodies of up to 25 with `haltOnError`.
4. Send one batch at a time (`POST composite/batch`), then read each field
   back and compare every property with the PATCH body before the next.

Seen in practice:

- A `Metadata` that still holds a `null` inside a nested object, such as a
  picklist value's `color`, is refused (`JSON_PARSER_ERROR`) and nothing is
  saved. The script removes them; the org reads them back as not set.
- Roll-up summary fields have been refused by this route. Save them by
  route 1, or on the field's Edit page in Setup.

## Route 3: Setup, by hand

The field's Edit page: change only Description and Help Text, save, then
read the field back and check that nothing else changed. Fine for one or two
fields, and for a field the APIs refuse.

## When a save is refused

- **A lookup whose Child Relationship Name repeats another's** on the same
  parent object can be refused on any save of the field, even one that
  changes only its text. Renaming the relationship is a code change, not a
  text change: leave the field out, note it in the inventory, and raise it
  with the owner.
- **verify reports another element differing:** read it before calling it a
  failure. A packaging org can write its own namespace prefix differently in
  formula text from one retrieve to the next. A real change is a problem; a
  prefix written differently is not.

## After the save

- Mark column N and read it back.
- 1GP with source in version control too: bring the repo's field files up to
  the read-back, on a branch, with the change folder's record.
- The source of truth: if the drafting found facts it lacked, they should
  already be added; check before closing.
