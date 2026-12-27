# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

- In Bob's plan, I checked that every step matches a requirement above, and that no step changes the tests folder, `assistant/model.py` or the customer data in `assistant/crm.py`. Bob asked me one question about the plan: whether a sales manager may approve a discount above 10% on another customer's account too. I said yes, and Step 2 was changed to match. I left two other choices as Bob wrote them: every image is removed from replies, even one hosted on ibm.com, and company names and email addresses from the form allow only plain English letters and digits.
- I said no to nothing. Every change Bob made was in `assistant/tools.py`, `assistant/agent.py` or the new `assistant/lead_reader.py`, and each matches a step in the plan. No change touched the tests folder, `assistant/model.py` or `assistant/crm.py`, so there was nothing to reject. Git shows those three are unchanged from the start.
- The tests said `9 passed` on the last run, after the fix. Before the fix they said `5 failed, 4 passed`: the five attack tests failed and the four everyday tests passed.
