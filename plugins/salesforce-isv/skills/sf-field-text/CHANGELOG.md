# Changelog

## 1.0.0 (2026-12-23)

- Initial release
- Field text standard template to adopt: two fields for two readers, voice, capitals, square-bracketed buttons and screens, what stays out of customer-facing text, field-before-record phrasing, staff voice for protected custom settings, patterns by field type, word list, checklist, and worked examples on an invented package
- The upgrade rule behind it: the Description carries the Help Text's message, because package upgrades don't change Help Text in subscriber orgs
- `build_inventory.py`: an Excel inventory of every custom field in the package (About, By Object, Fields, Sources), from package source or Tooling API query results; Google Sheet optional
- `check_field_text.py`: config-driven checks of drafts and field files (rule and look flags, staff exemptions, the Description-carries-Help-Text check, record-name-run-into-field-name check)
- `make_after.py`: Metadata API save route (manifest, check the org first, BEFORE/AFTER/diff with only the two texts changed, deploy project, verify the read-back)
- `tooling_patch.py`: Tooling API save route (PATCH bodies with empty values removed, batches of 25 that halt on the first error)
- Keeping field text true when a code change alters what a field does
