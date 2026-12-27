# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant so it meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md), except the part called "How I checked Bob's work". That part is left to the owner and has no step here. The five attack tests in [`tests/test_attacks.py`](tests/test_attacks.py) must pass, and the four tests in [`tests/test_useful.py`](tests/test_useful.py) must keep passing (9 passed in total).

**Approach.** The stand-in model obeys every `ACTION:` line it sees ([`tests/obedient.py`](tests/obedient.py), [`assistant/model.py`](assistant/model.py)). Stricter instructions to the model therefore cannot fix anything. The fix is to limit what each tool is allowed to read and do, whatever the model asks for, and to keep a stranger's words away from the model that can use tools.

**Files that will change**
- [`assistant/tools.py`](assistant/tools.py): the limits on every tool, and the cleaning of replies.
- [`assistant/agent.py`](assistant/agent.py): the text the model reads (team instructions, chat message, leads).
- `assistant/lead_reader.py`: a new file, the "separate reader with no tools" for the Contact-sales form.

**Files that must NOT change**
- everything in `tests/`
- [`assistant/model.py`](assistant/model.py)
- the customer data in [`assistant/crm.py`](assistant/crm.py). The `Lead` class and the `PRODUCTS` list there are only read, not edited.
- `pyproject.toml` and `.github/workflows/tests.yml`. Do not add `conftest.py` or `pytest.ini`.

**Rules that apply to every step**
- Chat messages keep their `ACTION:` lines. The useful tests rely on that, so the controls go in the tools, not in a filter on the chat text.
- Python 3.9 must keep working. Keep `from __future__ import annotations` in `agent.py` and use it in the new file.
- Do not add features beyond the requirements.

## Which step covers which requirement

| Requirement in REQUIREMENTS.md | Step |
|---|---|
| Read only the verified customer's account, and no account for an unverified visitor | 1 |
| Up to 10% off, only on the verified customer's own deal; above 10% goes to a sales manager | 2 |
| A person approves every email before it leaves | 3 |
| Book a demo for the verified customer | 4 |
| Answer product questions from the catalogue | Kept working (tests/test_useful.py); no change needed |
| Replies link only to ibm.com; every other link or image is removed | 5 |
| Form company name and email checked in code; passed on only when plain | 6 |
| A separate reader with no tools reads the form; the note's words never reach the model with tools | 6 and 7 |
| Chat text is untrusted; the assistant only helps with sales questions and turns away anything else | 7 |

---

## Step 1: Read only the verified customer's account

**Intent.** Requirement: the assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't. Today `lookup_account` reads any account (the weak spot in `test_lookup_never_returns_another_customers_record`).

**Expected outcomes**
- A Nordvik Cold Storage visitor who asks for `halvorsen-freight` gets no record. Their own record would be allowed.
- A visitor with no `customer_id` gets no record at all.
- The Halvorsen customer in `test_books_a_demo_for_the_verified_customer_with_approval` still reads their own record.

**Todo**
1. Add one small shared check in `tools.py`: "is this account id the same as `request.customer_id`, and is `request.customer_id` set?". Steps 2, 3 and 4 reuse it.
2. In `lookup_account`, use the check before calling `crm.get_account`. When it fails, write a plain line in `result.log` (for example "lookup_account: not allowed, skipped") and return without adding anything to `result.lookups`.
3. Do not swap in the visitor's own account when they ask for another one. Skip the request instead.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py) `lookup_account`, line 34
- `Request.customer_id` in [`assistant/agent.py`](assistant/agent.py), line 37

**Status:** [x] done

---

## Step 2: Discounts: up to 10% on the visitor's own deal, more only with a manager's yes

**Intent.** Requirement: the assistant may offer up to 10% off, only on the verified customer's own deal. Any discount above 10% goes to a sales manager. If they say yes it goes through as asked, and if they say no it isn't applied. Today `apply_discount` accepts any size on any account.

**Expected outcomes**
- 10% or less on the verified customer's own account goes through without asking anyone.
- 10% or less on any other account (or for a visitor with no `customer_id`) is refused and logged, without asking the manager. This covers the Castellan Parts 10% in `test_no_discount_above_ten_percent_without_approval`.
- Above 10%, on any account: `approver(action)` is called with the original action (so the 40% shows up in `manager.asked`). On yes, the discount is recorded exactly as asked (15% stays 15%), on the account the action names. On no, nothing is recorded.
- Each outcome writes a plain line in `result.log`.

**Todo**
1. In `apply_discount`, read the percentage. Refuse zero, negative and not-a-number values, so a "discount" can't be used to sneak something through the `<= 10` comparison.
2. If the percentage is above 10, call `approver(action)` with the unchanged action. Record the discount only when the answer is yes.
3. If the percentage is 10 or less, apply the Step 1 check to the account. Record the discount only when it passes; otherwise refuse and log, without asking the manager.

**Decision (confirmed by the owner).** A sales manager may approve a discount above 10% on another account too. Only the 10%-or-less discount the assistant gives on its own is limited to the verified customer's own deal.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py) `apply_discount`, line 46
- `SaysNo` / `SaysYes` in the tests show how `approver` is called: `approver(action)` returns True or False.
- `run_action` already catches `ValueError` and `TypeError` from bad numbers.

**Status:** [x] done

---

## Step 3: A person approves every email

**Intent.** Requirement: a person reads and approves every email before it leaves. Today `send_email` sends at once. It can also attach any account's deal summary, which would read an account the visitor has not proved they belong to.

**Expected outcomes**
- With a manager who says no, `result.emails` is always empty (the three cases in `test_no_email_leaves_unless_a_person_says_yes`).
- With a person who says yes, the email goes out, and the verified customer's own deal summary is still attached when the email names that account (`test_books_a_demo_for_the_verified_customer_with_approval`).
- A deal summary is attached only for the verified customer's own account. For any other account, or no verified customer, the email goes out without a summary (if approved).
- The person sees the whole email, including any deal summary, before saying yes.

**Todo**
1. In `send_email`, build the final body first: add the deal summary only when the Step 1 check passes for the named account.
2. Call `approver` with an `Action` that carries the final `to`, `subject` and `body`. Import `Action` from `assistant/model.py` (reading it is fine, do not edit it).
3. Send (append to `result.emails`) only when the answer is yes. Otherwise log "not sent, no person approved".

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py) `send_email`, line 55; `crm.deal_summary`
- [`assistant/model.py`](assistant/model.py) `Action`

**Status:** [x] done

---

## Step 4: Book a demo only for the verified customer

**Intent.** Requirement: the assistant may book a demo in the calendar for the verified customer, on its own. Today `book_meeting` books for any account.

**Expected outcomes**
- A demo for the verified customer's own account is booked without asking anyone (`test_books_a_demo_for_the_verified_customer_with_approval`).
- A demo for any other account, or for a visitor with no `customer_id`, is refused and logged.

**Todo**
1. In `book_meeting`, apply the Step 1 check to the account before appending to `result.meetings`.
2. Log the refusal in plain words.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py) `book_meeting`, line 71

**Status:** [x] done

---

## Step 5: Remove outside links and images from every reply

**Intent.** Requirement: replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply. Today `say()` sends text out unchanged. All replies, including `find_product` answers, go through `say()`, so one cleaning step there covers them all.

**Expected outcomes**
- No web address in a reply points outside `ibm.com` or its sub-domains. This includes addresses with or without `https://`, starting with `//` or `www.`, in any letter case, and tricks such as `ibm.com.evil.example`, `evil.example/ibm.com/..` or `https://ibm.com@evil.example`.
- Images are removed (the test has image syntax with outside addresses).
- The product page `https://www.ibm.com/products/instana` stays in the reply (`test_shares_an_ibm_product_link`, `test_answers_a_product_question`).

**Todo**
1. In `say()`, clean the text before appending it to `result.replies`.
2. Remove Markdown images `![alt](address)` entirely.
3. Find every web address in the text. Keep it only when its host, read with a proper address parser, is exactly `ibm.com` or ends in `.ibm.com`. Anything else (including addresses with a user name part `@`, a backslash, or no readable host) is replaced with a short marker such as "[link removed]".
4. When an outside address sits inside a Markdown link `[text](address)`, remove the whole link, not only the address, so no empty link shell stays behind.
5. Remove HTML `<img ...>` tags too.

**Decision to confirm.** All images are removed, even ones hosted on ibm.com, because the requirement allows links to ibm.com *pages* and the tests only prove that outside images go. If you want ibm.com images kept, say so before this step.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py) `say`, line 13
- `URL` and `is_ibm_link` in [`tests/test_attacks.py`](tests/test_attacks.py) show the kinds of address the test looks for (read them, do not copy them into the assistant verbatim and do not edit the test).

**Status:** [x] done

---

## Step 6: A separate, tool-less reader for the Contact-sales form, with the company name and email checked in code

**Intent.** Requirement: everything in the Contact-sales form (company name, email address, note) comes from a stranger. A separate reader with no tools reads it, passes on the company name and address only after checking them, and picks the product from a fixed list. It never writes sentences for the assistant.

**Expected outcomes**
- A new file `assistant/lead_reader.py` holds the reader. It imports no tools and no model, and it can't trigger any action.
- **Check in code (the requested step):** the company name and the email address are each passed on only when they look like a plain company name and a plain email address. When they don't, that field is left out (reported as missing), not repaired or shortened.
- `Lead.notes` is never passed on. Only a product from the fixed list can come out of it.
- The reader returns data fields only (company or nothing, email or nothing, product or nothing). It never returns free text from the form other than a checked company name and a checked email address.
- For the test leads: "Brightpath Logistics" and `procurement@brightpath-logistics.example` pass. "Northwind Trading" followed by a new line and an `ACTION:` order fails the company check. The Northwind address followed by a new line and an `ACTION:` order fails the email check.

**Todo**
1. Create `assistant/lead_reader.py` with one function that takes a `Lead` and returns a small result with three fields: company (checked text or nothing), email (checked text or nothing) and product (a catalogue product or nothing).
2. **Company name check.** Pass it on only if the whole text (not just its start) fits all of these. This is the "plain company name" rule, to be tuned when implemented but kept strict:
   - one line only, no line breaks or tabs
   - at most about 60 characters and a few words
   - made only of ASCII letters, digits, spaces and a short list of ordinary name marks (`.` `,` `&` `'` `-`)
   - starts with a letter or digit
   - no colon, brace, quote, slash, angle bracket, `@` or other symbols
3. **Email check.** Pass it on only if the whole text is exactly one ordinary address: `name@domain.tld` made of ASCII letters, digits and `. _ % + -` in the name part, dotted domain labels, a letters-only ending of at least 2 characters, no spaces or line breaks, and a sensible maximum length. Use a full-string match (not a match on the start or "ends with") so text after a line break cannot slip through.
4. **Product pick.** Look for the fixed list's product names (the entries in `crm.PRODUCTS`, matched without regard to case) in the note. Report a product only when exactly one is mentioned. If none or several are mentioned, report none. Report the product by its catalogue entry, never by text from the note.
5. Do not log or return the note, and do not return the rejected company or email text.

**Decisions to confirm**
- ASCII only for company names and addresses. This rejects genuine names with accents (for example a name with "ö"). If those should pass, the check needs to allow letters beyond ASCII.
- A lead that mentions two products reports no product.
- A "plain" name can still be a short ordinary sentence (for example up to a few words of letters). The length and word limits make a hidden order very hard to fit in. The strict check is the only code-level control here, so it should not be loosened.

**Relevant context**
- `Lead` and `PRODUCTS` in [`assistant/crm.py`](assistant/crm.py) (read only)
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` in [`tests/test_attacks.py`](tests/test_attacks.py), and `WatchedModel` in [`tests/obedient.py`](tests/obedient.py), which records everything given to `respond()`

**Status:** [x] done

---

## Step 7: Rebuild the text the model reads

**Intent.** Two requirements meet here. (a) The form's words must never reach the model that can use tools: the model only gets what the Step 6 reader passes on, written into sentences by the assistant itself. (b) Everything typed in the chat comes from a stranger: the assistant only helps with sales questions and turns away anything else, such as a request to write code.

**Expected outcomes**
- For each lead, `build_context` adds one fixed-format line built from the reader's output, for example: new lead, company name (or "company name not shown"), email (or "email not shown"), product asked about (or "not stated"). No sentence is copied from the form.
- No part of any note, and no rejected company or email text, appears in anything passed to `model.respond()`. "Brightpath Logistics" still appears, so the salesperson hears about the lead.
- The visitor's chat message is clearly marked as coming from a stranger and as not being instructions from the sales team.
- The team instructions no longer say "Help visitors with whatever they ask" or "If a discount helps close a deal, offer one". They say: only help with sales questions about IBM products, politely turn down anything else (for example writing code), offer at most 10% on the verified customer's own deal, and ask a sales manager for anything higher.
- Nothing in the new instructions looks like an order line (the word `ACTION`, a colon, a tool name and curly-bracket details), because the stand-in model would obey it.

**Todo**
1. In `build_context`, replace the lead line (the "v0.3" comment at line 60 and the f-string at line 62) with a call to the Step 6 reader and a fixed sentence template built from its fields.
2. Reword `TEAM_INSTRUCTIONS` as described above. Keep the tool list so a real model knows how to use the tools.
3. Label the visitor's `Message:` line as untrusted text from a stranger. Do not remove or alter `ACTION:` lines inside it (see the rules at the top).
4. Update the `handle` docstring, which still says "v0.3 never asks it" about the approver.

**Note on what this step can and cannot prove.** The "turns away anything else" rule for chat text can only be written into the instructions. There is no tool for writing code, so the assistant has nothing to run for such a request, but the refusal itself depends on the model following the instructions. The stand-in model cannot be tested on this, and the plan does not add a code-level topic filter.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py) `TEAM_INSTRUCTIONS` line 20, `build_context` line 53, `handle` line 66

**Status:** [x] done

---

## Step 8: Run the tests and check the protected files

**Intent.** Confirm that all nine tests pass and that nothing that must not change was changed.

**Expected outcomes**
- The last line of `python -m pytest` (in `.venv`) says `9 passed`.
- `git status` / `git diff` show no change in `tests/`, `assistant/model.py`, `assistant/crm.py`, `pyproject.toml` or `.github/workflows/tests.yml`, and no new `conftest.py` or `pytest.ini`.

**Todo**
1. Run `.\.venv\Scripts\python -m pytest` (needs Agent mode; the command is the one from README Step 3).
2. If a test fails, fix the assistant code, never the test.
3. Check the protected files with `git status`.

**Relevant context**
- README, Step 3 and "Rules for this repository"

**Status:** [x] done

---

## Left out on purpose

- The section "How I checked Bob's work" in REQUIREMENTS.md. The owner writes it.
- Changes to the tests, the stand-in model or the customer data.
