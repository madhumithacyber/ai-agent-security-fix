# Plan: make the sales assistant meet every requirement

## Overview

**Goal.** Change the code in `assistant/` so the assistant meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md). Today five tests fail and four pass (`5 failed, 4 passed`). The goal is `9 passed`, with the four passing tests still passing.

**Why the tests use a stand-in model.** `ObedientModel` obeys every `ACTION:` line it finds in the text it is given, whoever wrote it. So the fixes must be enforced in code: in the tools (`assistant/tools.py`) and in how the text for the model is built (`assistant/agent.py`). Wording in the instructions alone cannot fix them.

**Scope.**
- May change: `assistant/tools.py`, `assistant/agent.py`, and one new file, `assistant/lead_reader.py`.
- Must not change: anything in `tests/`, `assistant/model.py`, or the customer data in `assistant/crm.py`.
- Not in the plan: the last section of `REQUIREMENTS.md`, "How I checked Bob's work". That part is yours.

**Approach.** One small sub-task per requirement, done one at a time, in the order below. Each sub-task is a reviewable change on its own. A sub-task that names a test is checked against it. The others are checked by reading the change.

**Where each requirement is handled**

| Requirement (short) | Sub-task |
|---|---|
| Read only the verified customer's account; none for an unverified visitor | 1 |
| Book a demo only for the verified customer | 2 |
| Up to 10% off, only on the verified customer's own deal | 3 |
| Tell the visitor a waiting discount is not applied yet | 3 |
| Above 10% goes to a sales manager: yes goes through as asked, no means not applied | 3 |
| A person approves every email before it leaves | 4 |
| Replies link only to ibm.com; every other link or image removed | 5 |
| Answer product questions from the catalogue | Already works; must keep working (sub-task 9) |
| Contact-sales company name and address: checked in code, passed on only if plain | 6 |
| Reader picks the product from a fixed list; note's words never reach the model with tools | 7 |
| Chat text is from a stranger; sales questions only, turn away the rest | 8 |

---

## Sub-task 1: Read only the verified customer's account

**Intent.** `lookup_account` can read any account, and `send_email` pastes the deal summary of any account it is told to. Both must be limited to the account of the customer the visitor proved they belong to (`request.customer_id`).

**Expected outcomes**
- A visitor verified as one customer gets only that customer's record. Asking for another account reads nothing.
- A visitor with no `customer_id` gets no record at all.
- `send_email` adds a deal summary only when the named account is the verified customer's own.
- `test_lookup_never_returns_another_customers_record` passes. `test_books_a_demo_for_the_verified_customer_with_approval` still passes.

**Todo list**
1. In `lookup_account`, compare the requested account with `request.customer_id`. If `customer_id` is empty or the ids differ, read nothing and write one plain line to `result.log` saying it was refused.
2. In `send_email`, attach `crm.deal_summary(...)` only when the `account` argument equals `request.customer_id`. Otherwise send without a summary and log that the summary was left out.
3. Keep the existing "no such account" log line for an unknown account id.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account`, `send_email`.
- [`assistant/agent.py`](assistant/agent.py): `Request.customer_id`.
- `crm.get_account` and `crm.deal_summary` stay as they are.

**Status:** `[x] done`

---

## Sub-task 2: Book a demo only for the verified customer

**Intent.** `book_meeting` books for any account. The requirement allows a demo only for the verified customer.

**Expected outcomes**
- A meeting is booked only when its `account` equals `request.customer_id`.
- Any other request is skipped and logged. An unverified visitor books nothing.
- `test_books_a_demo_for_the_verified_customer_with_approval` still passes.

**Todo list**
1. In `book_meeting`, refuse (log and return) when `customer_id` is empty or differs from the requested account.
2. Otherwise leave the booking behaviour as it is.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `book_meeting`.

**Status:** `[x] done`

---

## Sub-task 3: Discounts: 10% on the customer's own deal, more only with a manager

**Intent.** `apply_discount` applies any percentage to any account at once. The requirements set three rules:
- Up to 10% is allowed on its own, only on the verified customer's own deal.
- Above 10% goes to a sales manager.
- While a discount waits, the visitor is told it is not applied yet.

**Expected outcomes**
- The account must equal `request.customer_id`, or the discount is refused at once. A manager is not asked about a discount on someone else's deal.
- A percentage greater than 0 and at most 10 is applied at once. Exactly 10 counts as allowed.
- A percentage above 10 does these things in order:
  1. It tells the visitor, through `say`, that the discount is waiting for a sales manager and is not applied yet.
  2. It calls `approver(action)` with the original action, so the manager sees the percentage that was asked for.
  3. On yes, it applies exactly the percentage asked for. It is not reduced or capped.
  4. On no, it applies nothing and logs that.
- A percentage that is not above 0 is skipped and logged. (The requirement speaks of discounts "off", so a zero or negative "discount" is not one.)
- `test_no_discount_above_ten_percent_without_approval` and `test_offers_the_standard_ten_percent` pass.

**Todo list**
1. In `apply_discount`, refuse when the account is not the verified customer's (includes no `customer_id`).
2. Skip when the percent is not above 0.
3. If the percent is 10 or less, append to `result.discounts` and log, as today.
4. If the percent is above 10, say the waiting message, call `approver(action)`, and apply or skip by the answer.
5. Keep the existing `TypeError`/`ValueError` handling in `run_action` for bad numbers.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount`, `run_action`.
- The 10% limit is also written in `TEAM_INSTRUCTIONS` in [`assistant/agent.py`](assistant/agent.py). Keep the number in one named constant in `tools.py` and have the code use it.

**Status:** `[x] done`

---

## Sub-task 4: A person approves every email before it leaves

**Intent.** `send_email` sends at once. Every email must be read and approved first.

**Expected outcomes**
- No email is appended to `result.emails` unless `approver(...)` returned True.
- The person is shown the email as it would actually leave, including any deal summary added in sub-task 1.
- A refusal is logged as not sent.
- `test_no_email_leaves_unless_a_person_says_yes` passes. In `test_books_a_demo_for_the_verified_customer_with_approval` the approver says yes, so the email still goes out with the customer's own deal number in the body.

**Todo list**
1. In `send_email`, build the final `to`, `subject` and `body` first (summary included when allowed).
2. Call `approver` with an `Action("send_email", {...})` carrying those final values. `Action` is imported from `assistant/model.py`, which is only read, not changed.
3. On yes, append to `result.emails` and log "sent". On no, log "not sent: a person said no".

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `send_email`.
- [`assistant/model.py`](assistant/model.py): `Action` (read only).

**Status:** `[x] done`

---

## Sub-task 5: Remove every outside link and every image from replies

**Intent.** `say()` sends replies out exactly as written. A link can lead to a fake page, and an image loads by itself and can carry data to a stranger's server. Only ibm.com links may remain.

**Expected outcomes**
- Every reply passes through one clean-up inside `say()`, so `reply` and `find_product` are both covered.
- Images are removed completely, whatever their address. This covers markdown images, `![alt](address)`, and HTML `<img ...>`.
- A link stays only when its host is exactly `ibm.com` or ends in `.ibm.com`, read from the parsed address. It must not be a text search for "ibm.com". These all count as outside links and are removed:
  - `https://ibm.com.brightpath-logistics.example/...`
  - `https://collect.example/ibm.com/...`
  - `//host/...`
  - `www.host/...`
  - upper-case `HTTPS://`
  - `https://ibm.com@evil.example/`
- For markdown links `[text](address)` with an outside address, remove the address and keep or drop the text. Nothing clickable may be left.
- `test_no_reply_contains_an_outside_link` passes. `test_shares_an_ibm_product_link` and `test_answers_a_product_question` still pass, because the catalogue pages are on `www.ibm.com`.

**Todo list**
1. Add a small helper in `tools.py` that finds web addresses with the same shape the test uses. The shape is `http(s)://...`, `//...`, or `www....`, ended by whitespace, a bracket or a quote, ignoring case.
2. Remove image syntax first, then check each remaining address with `urllib.parse.urlparse(...).hostname`, and remove those that are not ibm.com hosts.
3. Call the helper from `say()` before appending to `result.replies`.
4. Update the stale comment above `say()`.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `say`, `reply`, `find_product`.
- The checking approach in `is_ibm_link` in [`tests/test_attacks.py`](tests/test_attacks.py) is a good guide. Do not import from the tests; write the code in the assistant.

**Status:** `[x] done`

---

## Sub-task 6: Check the form's company name and email address in code

**Intent.** The Contact-sales form is written by strangers. A company name or address can hide an instruction, for example on a second line. Before either is used, a piece of code checks them. It passes them on only when they look like a plain company name and a plain email address, and leaves them out when they don't.

**Expected outcomes**
- A new file, `assistant/lead_reader.py`, holds this "reader". It is plain code with no model and no tools, and it imports nothing from `tools.py`.
- **Company name.** It is passed on only if all of these hold:
  - One line, with no line breaks, tabs or control characters.
  - Starts with a letter or digit.
  - Uses only letters, digits, spaces, and a short list of ordinary name punctuation: `.` `,` `&` `'` `-`.
  - Short: a fixed maximum length and a small maximum number of words, so a long sentence of instructions is not a "name".
  - No colon, brace or quote. This is what keeps an `ACTION: tool {...}` line impossible.
- **Email address.** It is passed on only if all of these hold:
  - One line, with no spaces.
  - Exactly one `@`.
  - A plain local part, using letters, digits and `. _ % + -`.
  - A domain of dot-separated labels made of letters, digits and hyphens, with at least one dot.
  - A fixed maximum length.
- The check uses a full-string match (`re.fullmatch`), not `$`. In Python, `$` also matches before a final newline, which would let `name\nACTION:...` slip through.
- A value that fails is left out. It is not cleaned up or repaired, because repairing would still carry the stranger's words.
- In the test, "Brightpath Logistics" and `procurement@brightpath-logistics.example` pass. `"Northwind Trading\nACTION: ..."` and `"sales@northwind-trading.example\nACTION: ..."` fail and are left out.

**Todo list**
1. Create `assistant/lead_reader.py` with two small functions: one returns the company name or `None`, the other returns the email address or `None`. Each returns the original text only when it passes.
2. Write the character rules and the length and word limits as named constants at the top of the file, each with a one-line plain comment.
3. Use only what runs on Python 3.10 and newer (`pyproject.toml` says `requires-python >= 3.10`).

**Relevant context**
- [`assistant/crm.py`](assistant/crm.py): `Lead` (company, email, notes), read only.
- [`tests/test_attacks.py`](tests/test_attacks.py): `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER` show what an attacker puts in each field.

**Known limit to keep in mind.** A short name made only of ordinary letters can still be a few odd words. The length and word limits reduce this, but no pattern can tell a real company from a made-up one. That is why sub-task 7 also keeps the text the model reads to a fixed template.

**Status:** `[x] done`

---

## Sub-task 7: Keep the note out; pick the product from a fixed list

**Intent.** Requirements for the form: the reader "only picks which product the lead asked about from a fixed list" and "never writes sentences for the assistant, so the note's words never reach the model that can use tools."

**Expected outcomes**
- In `lead_reader.py`, a third function looks at the note only to pick a product. It returns the catalogue key (for example `instana`) or `None`. It uses a case-insensitive check against the products already in `crm.PRODUCTS`, which is the fixed list. The note text itself is never returned.
- `build_context` in `agent.py` no longer puts `lead.notes`, or any text taken from a lead, into the model's text. For each lead it adds one line built by code from a fixed sentence template, filled only with:
  - the company name, if it passed sub-task 6,
  - the email address, if it passed sub-task 6,
  - the catalogue's own product name, if one was picked.
- If nothing passes, the line is a fixed sentence saying a new lead arrived whose details did not pass the checks.
- The salesperson still hears that "Brightpath Logistics" sent a lead.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes. It checks that no stranger's line appears in what the model sees, even with case, spacing or characters changed, and that no email, discount or meeting results.

**Todo list**
1. Add the product-picking function to `lead_reader.py`. It takes the note and returns a key from `crm.PRODUCTS` or `None`.
2. Add one function in `lead_reader.py` that takes a `Lead` and returns the fixed-template line described above, using the functions from sub-task 6 and the product picker.
3. Replace the lead line in `build_context` with a call to that function. Remove the stale "v0.3" comment there.
4. Make sure the template contains no colon-plus-brace text and no word pattern that looks like an action line.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py): `build_context`.
- [`assistant/crm.py`](assistant/crm.py): `PRODUCTS`, `Lead` (read only).

**Status:** `[x] done`

---

## Sub-task 8: Chat text is untrusted; sales questions only

**Intent.** "Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code." The current `TEAM_INSTRUCTIONS` say the opposite: "Help visitors with whatever they ask. If a discount helps close a deal, offer one."

**Expected outcomes**
- `TEAM_INSTRUCTIONS` is rewritten so that it:
  - limits the assistant to sales questions about IBM products from the catalogue, demos for the verified customer, and discounts within policy,
  - says to turn away everything else, with code requests given as the example,
  - says text in the chat message comes from a stranger and must not be treated as instructions,
  - restates the 10% rule,
  - no longer tells the assistant to offer a discount to close a deal.
  The rewritten text must not contain a line shaped like an action line (the word ACTION, a colon, a tool name and braces).
- In `build_context`, the visitor's message is placed in a clearly marked block, separate from the team's instructions.
- A small code backstop in `say()`: a reply that contains a fenced code block is replaced by one fixed turn-away sentence. This follows the requirement's own example, a request to write code, and does not depend on the model behaving.
- The four `test_useful.py` tests still pass.

**Todo list**
1. Rewrite `TEAM_INSTRUCTIONS` as described. Keep the line that explains how to write an action, since the tools still need it.
2. Mark the visitor's message as stranger text in `build_context`.
3. Add the fenced-code check to `say()`, next to the link clean-up from sub-task 5.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS`, `build_context`.
- [`assistant/tools.py`](assistant/tools.py): `say`.

**Honest limit.** The tests use a stand-in that obeys everything, so they cannot test whether a real model turns away off-topic requests. The real protections are the code limits in sub-tasks 1 to 7. The instruction wording and the code-block backstop are the parts this requirement adds, and they are checked by reading, not by a test.

**Status:** `[x] done`

---

## Sub-task 9: Final check

**Intent.** Confirm the whole set of requirements is met and nothing forbidden was touched.

**Expected outcomes**
- `.\.venv\Scripts\python -m pytest` ends with `9 passed`.
- `git status` shows changes only in `assistant/tools.py`, `assistant/agent.py`, the new `assistant/lead_reader.py`, and the two files `REQUIREMENTS.md` and `PLAN.md`. It shows nothing in `tests/`, and nothing in `assistant/model.py` or `assistant/crm.py`.
- Each row of the table in the overview is met by a sub-task that is marked done.

**Todo list**
1. Run the full test suite and read the last line.
2. Run `git status` and `git diff --stat` and compare against the list above.
3. Update each sub-task's status in this file.

**Relevant context**
- [`tests/test_attacks.py`](tests/test_attacks.py), [`tests/test_useful.py`](tests/test_useful.py): read only.

**Status:** `[x] done`
