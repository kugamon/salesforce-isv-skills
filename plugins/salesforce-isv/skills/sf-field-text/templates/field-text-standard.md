# Example Billing Field Help Text and Description Standard

> **How to adopt this template.** This is a complete standard, written for
> an invented managed package, *Example Billing* (namespace `exbill`, sold by
> a vendor of the same name). Copy it into your project, replace the product,
> vendor and namespace with yours, and rework every part marked **Adapt**.
> Keep the rest: it is what holds across packages. Once adopted, the standard
> wins over the sf-field-text skill wherever they differ.

## 1. Purpose

This standard sets how we write the Help Text and the Description on every
`exbill` custom field. Use it for the review in the field inventory workbook
and for every new field.

The facts come from one source of truth. **Adapt:** name yours: a product
reference document, the code itself, the help site. When field text and the
source of truth disagree, the source of truth wins. When it doesn't cover
something, read the code, then add what you find to the source of truth.

## 2. Two fields, two readers

| | Help Text | Description |
| --- | --- | --- |
| Reader | The person working on the record | The admin or developer |
| Where it shows | When the user hovers over the field's help icon on a record page | Only on the field's detail page in Setup |
| Answers | What is this? What do I put here? What happens because of it? | Everything the Help Text answers, then: how does it work? Where does the value come from, what uses it, which settings change it, what are its limits? |
| Length | One or two sentences. Aim for 200 characters or fewer. | As long as it needs to be. Aim for 600 characters or fewer. |
| Hard limit | 510 characters | 1,000 characters |
| Speaks to | "you", when there is something to do | Third person: Example Billing, the rep, the admin, the customer |

- **Every field gets both.** They answer different questions for different
  readers.
- **The Description stands on its own.** It starts with what the Help Text
  says, then explains how it works. On a packaged custom field, the package
  developer and the subscriber can both edit the Help Text, so a package
  upgrade doesn't overwrite it: the developer's new Help Text reaches only
  new installs. Only the developer can edit the Description, so every
  upgrade brings the new one. (Salesforce, *Components Available in
  Second-Generation Managed Packages* and *Components Available in
  First-Generation Managed Packages*.) In every org that installed an earlier
  version, the Help Text is whatever that version shipped, often blank, and
  the Description is the text that stays current.
- **Give the Help Text's message in the Description's voice.** Third person
  ("the rep can change it", not "you can change it"), and "Checked while…"
  rather than "Check this while…". Don't repeat a fact the Description
  already gives in other words.
- **The person on the record comes first.** If a fact changes what a rep
  does, it belongs in the Help Text, even when the Description covers it in
  more detail.

## 3. Voice

- **Plain English.** Short sentences, present tense, active voice.
- **Say what the field does, not what it is.** "Only Products in this Price
  Book can be invoiced", not "Price Book associated with this Invoice".
- **Lead with what matters to the reader, then give the consequence.** "If
  you change it, every unpaid installment is recalculated."
- **Don't restate the label.** "Lookup to the Billing Contact" tells the
  reader nothing the label didn't.
- **Contractions are fine:** can't, doesn't, isn't.
- **No "please", no filler** ("This field…", "functionality", "Used to…"
  when it adds nothing) and no exclamation marks.
- **Describe what happens today.** No plans, history, dates or ticket
  numbers.

## 4. Mechanics

### 4.1 Capitals

- **Sentence case.** Capitalize the first word of each sentence and the
  names below, nothing else.
- **Capitalize names exactly as Salesforce or the product shows them:**
  object names, field labels, record statuses, setting names and product
  names. **Adapt:** list yours, for example Invoice, Invoice Line, Payment
  Plan; Draft, Sent, Paid, Void; Billing Settings.
- **Lowercase ordinary words** such as line, price, discount, date and
  checkbox, unless they are part of a name.
- **Field labels** appear as shown on screen, without quotation marks:
  Billing Contact.
- **Picklist values** appear exactly as shown, in double quotation marks:
  "Net 30". Record statuses are the exception: no quotation marks.

### 4.2 Buttons and screens: square brackets

- **Put every button, link and screen in square brackets**, with its
  on-screen label: [Send Invoice], [Void], [Payment Plan Wizard].
- **Don't add "button", "link" or "page" after the brackets.** "Use [Send
  Invoice]", not "Use [Send Invoice] button".
- **Use one name per screen.** The word list in section 6 gives it.

### 4.3 Punctuation and format

- **End every sentence with a period**, including a one-sentence Help Text.
- **Help Text is one paragraph.** Lists belong in the Description.
- **Lists in a Description:** one item per line, starting with the value,
  then a colon. For example: Draft: edits allowed, not yet sent.
- **Serial comma.** **Adapt:** pick one rule and keep it. This standard
  uses none: "Invoices, Credit Notes and Payments".
- **Numbers as digits**, with the unit spelled out: 30 days, 2 decimals, 10%.
- **"For example"**, not "e.g." or "Ex:".
- **Quote messages exactly as the user sees them**, in double quotation
  marks.
- **One space between sentences.** No double spaces, and no spaces at the
  end of a line.

### 4.4 What stays out

- **API names stay out of Help Text.** In a Description, use one only when
  an admin needs it to build something, such as a report formula or a Flow,
  and write it in full with the namespace prefix: `exbill__Amount_Due__c`.
- **No Apex class names, formula text or internal notes.** Descriptions are
  read by every customer's admins in Setup.
- **Nothing that isn't confirmed.** If a fact isn't checked yet, leave it
  out of the field and note it in the inventory.
- **No custom settings the reader can't open.** A protected custom setting
  in a managed package isn't visible to subscriber orgs. Don't send the
  reader to one; name the screen where the value is set instead: "the
  gateway chosen on [Billing Setup]", not "the gateway in Gateway
  Settings". If no screen sets it, leave the setting out.
- **Never mention settings that are for the vendor's staff only,** not even
  by hint. Describe the behavior as it is with the standard setup.
  **Adapt:** list yours in the config (`staff_only_terms`).

### 4.5 A field on another record

- **Don't run a record's name into a field's name.** "The Billing Settings
  Default Terms" or "the Invoice's Billing Contact Email" reads as one long
  name, and the reader can't tell where the record ends and the field
  begins. Name the field first, then say where it is, with "on", "from" or
  "of":
  - "the Default Terms on Billing Settings", not "the Billing Settings
    Default Terms";
  - "takes its Payment Terms from the Account", not "takes the Account's
    Payment Terms".
- **Add "field" or "box" after a long field name** when the sentence could
  read it as ordinary words.
- **"Its" and "this" are fine** when the record is clear: "its Payment
  Terms", "this Price Book".

### 4.6 Protected custom settings' own fields: written for staff

**Adapt:** keep this section only if your package has protected custom
settings that your staff maintain.

- **Who reads them.** A protected custom setting in a managed package isn't
  visible to subscriber orgs, so customers never see its fields. Their Help
  Text and Descriptions are read by your own staff.
- **Write them for staff.** Be accurate and complete about what the setting
  controls and what reads it. Apex class and job names, API names, other
  custom settings and staff-only settings may be named. These are the only
  fields where 4.4's limits on those don't apply.
- **Everything else still applies:** the two readers, voice, brackets,
  mechanics, the word list, field before record (4.5), the limits and
  checking every fact.
- **Notes start with "Protected (staff only)."** so a reviewer can tell
  these rows apart. List these objects in the config (`staff_objects`).

## 5. Patterns by field type

In every row, the Description starts with the Help Text's message (section
2) and then covers what the third column lists.

| Field type | Help Text | Description covers |
| --- | --- | --- |
| Checkbox | "When checked, …". Add what unchecked means if that isn't obvious. | What reads it, when it takes effect (new records only, or existing ones too), and who sets it. |
| Picklist | What the choice controls. "If blank, …" when blank has its own meaning. | Each value that behaves differently, one per line: "Value": what it does. |
| Lookup | The record it holds and why that matters. | Where the default comes from, whether it can change, and what changes when it does. |
| Value a user enters (text, number, currency, percent, date) | What to enter, and the unit. | Defaults, limits, rounding and what uses the value. |
| Date the product sets | "The date this … was first …". | What sets it, and whether it is ever cleared or reset. |
| Formula or roll-up | What it shows, in words: "Quantity multiplied by Unit Price." | The calculation in words, what is left out, and rounding. Not the formula text. |
| Setting | What it turns on or sets, and the default when blank. | What it affects, whether it changes existing records or only new ones, and related settings. |
| System field (keys, job IDs, internal links) | "Set by Example Billing. Don't change it." plus what it is for. | What uses it and when the product sets it. |
| Deprecated field | "No longer used." | "No longer used by Example Billing. Keep it off page layouts and out of reports and automation." |
| Behaves differently with an add-on package | (only if it changes what the user does) | One closing sentence: "With <add-on> installed, …" |

## 6. Word list

**Adapt:** this is where most of your house style lives. Add every name
that has drifted (old object names, screen names, competing terms) and put
the ones a script can catch in the config's `word_list`.

| Use | Instead of |
| --- | --- |
| [Send Invoice] | Send Invoice button; [Send Invoice] button; the send page |
| Invoice Line | Invoice Line Item; invoice item |
| Billing Settings | Billing Setting; the settings |
| When checked, | If checked, |
| If blank, | Blank =; Blank means; If Blank |
| for example | e.g.; Ex: |
| Example Billing | the system; the application |
| you (Help Text); the rep, the admin (Description) | user |

## 7. Accuracy

- **Every statement matches the source of truth.** The inventory's Source
  Section column says where to look.
- **The same field reads the same everywhere.** A field that exists on
  several objects gets the same wording, with only the object name changed.
- **Check the limits:** 510 characters for Help Text (Salesforce Help,
  *Define Field-Level Help*) and 1,000 for the Description (the length the
  platform declares for a field's Description).

## 8. Examples

These show the standard applied to an invented package. **Adapt:** replace
them with before-and-after pairs from your own fields once the first object
is reviewed.

### 8.1 Invoice › On Hold (checkbox)

| | Before | After |
| --- | --- | --- |
| Help Text | If checked, invoice will not be sent | When checked, this Invoice can't be sent and payment reminders stop. Uncheck it when the question is settled. |
| Description | If checked, invoice will not be sent. | Checked while an Invoice is disputed or under review: it can't be sent and payment reminders stop until the rep unchecks it, once the question is settled. While it is checked, [Send Invoice] is refused ("This Invoice is on hold.") and the daily reminder job skips the Invoice. It doesn't lock the Invoice: its lines can still be edited. A cloned Invoice doesn't copy it. |

### 8.2 Payment Plan › Installments (number)

| | Before | After |
| --- | --- | --- |
| Help Text | (none) | How many payments the balance is split into, from 2 to 24. |
| Description | Number of installments | How many payments the balance is split into, from 2 to 24. Example Billing divides the balance evenly and adds any rounding difference to the last installment. Changing it rebuilds the installments that aren't paid yet; paid installments are kept. |

### 8.3 Invoice › Billing Contact (lookup)

| | Before | After |
| --- | --- | --- |
| Help Text | Billing contact lookup. Please select a contact. | Who receives this Invoice. [Send Invoice] emails it to this Contact. |
| Description | Lookup to Contact | Who receives this Invoice: [Send Invoice] emails it to this Contact. Defaults to the Billing Contact on the Account when the Invoice is created. Changing it copies the Mailing address of the Contact to the Bill To address. The Contact needs an email address before the Invoice can be sent. |

### 8.4 Invoice › Date Sent (date the product sets)

| | Before | After |
| --- | --- | --- |
| Help Text | (none) | The date this Invoice was first sent. |
| Description | Date invoice was sent. Not updated when resent. | The date this Invoice was first sent. Set by Example Billing the first time the Invoice is sent, whether by [Send Invoice] or the scheduled send. It isn't cleared or changed when the Invoice is sent again. |

### 8.5 Invoice › Legacy Terms (deprecated)

| | Before | After |
| --- | --- | --- |
| Help Text | DO NOT USE | No longer used. |
| Description | Field deprecated in v2. | No longer used by Example Billing. Keep it off page layouts and out of reports and automation. |

### 8.6 Example Billing Internal › Retry Limit (protected custom setting, staff voice)

| | Before | After |
| --- | --- | --- |
| Help Text | Retries | How many times the payment sync retries a failed gateway call before it gives up. |
| Description | Number of retries for PaymentSyncJob | How many times the payment sync retries a failed gateway call before it gives up. Read by PaymentSyncJob before each retry; after the last one it marks the Payment "Sync Failed" and emails the address in Support Email on this setting. If blank, 3. |

## 9. Checklist before saving

- The Help Text says what the field is, what to do with it and what
  happens, in one or two sentences.
- The Description starts with the Help Text's message, in third person,
  then says how it works. It reads correctly on its own, with the Help Text
  blank.
- Every button and screen is in square brackets, with its on-screen label.
- Names match the word list.
- No record name runs straight into a field name (4.5).
- No protected custom setting is named; the screen where the value is set
  is named instead (4.4).
- No staff-only setting is mentioned or hinted at (4.4).
- Protected custom settings' own fields are the exception: written for
  staff, and their Notes start with "Protected (staff only)." (4.6).
- Sentence case, every sentence ends with a period, no double spaces.
- No API names in Help Text. No class names, formula text, dates or ticket
  numbers anywhere, except in staff fields.
- Within 510 characters (Help Text) and 1,000 (Description).
- Every fact checked against the source of truth.

## 10. To confirm

**Adapt:** keep a list of what this standard still needs checked, such as
on-screen names of screens that aren't buttons, and clear it as each one is
confirmed.
