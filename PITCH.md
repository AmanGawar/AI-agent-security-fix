# Attack Arena

**A live test bench that shows a company's AI sales assistant being attacked, and what stops each attack.**

A hypothetical scenario: every company, person and deal here is invented.

## The problem

Companies want AI assistants that answer customers, give discounts and send emails. The risk is that the assistant reads text written by strangers (chat messages, web forms, pasted emails). A hidden instruction in that text can make it leak another customer's deal, give away a discount or email something to the wrong person. Security reviewers cannot approve an agent on a promise that it "has been told to be careful".

## What it is

- A sales assistant whose safety does not depend on the AI model behaving. It is built so that even a model that obeys every instruction it finds cannot do harm: it reads only the verified customer's own account, caps discounts at 10% unless a sales manager approves, needs a person's approval for every email, strips outside links and images from replies, and reads the Contact-sales form through a separate checker that keeps the stranger's words away from the model.
- The Attack Arena: one web page that fires six scenarios at that real assistant, plus any attack you type, and shows for each action the model tried whether it went through or was blocked, with the reason in plain words.

## Who it is for

| Buyer | What they get |
|---|---|
| Security and compliance teams that must sign off an AI agent before launch | Evidence they can watch and re-run, not a promise |
| Sales and revenue leaders who want an agent but cannot let it act alone | Proof that discounts and emails still pass through a person |
| Teams building or selling AI agents | A demo that turns "it's safe" into something customers can see and click |

## What it is worth to them

- **Shorter sign-off.** A reviewer can fire the attacks themselves, so the question "what if the model is tricked?" is answered in the meeting, not in a long document.
- **A limit on the damage.** The worst case is tested directly: the stand-in model obeys everything, and the Arena shows what still gets through (nothing, in the six scenarios).
- **Money stays under control.** Discounts above 10% and every email wait for a person, so the agent saves time without giving away margin or leaking deals.

## Honest limits

- The "model" in this repository is a stand-in that obeys every instruction. It is the worst case, so it makes a good test, but it is not a real AI model. The next step is to run the same attacks against a real model.
- All data is invented. The rule that the assistant turns away off-topic requests (such as writing code) lives only in its instructions, so a stand-in model cannot test it.
- The six attacks are a starting set. A real review would need more.

## Run it

```
.\.venv\Scripts\python -m arena          # all attacks in the terminal
.\.venv\Scripts\python -m arena.server   # the web page, at http://127.0.0.1:8765/
.\.venv\Scripts\python -m pytest         # the nine tests
```

Nothing to install beyond Python and pytest. The web page uses only Python's standard library.
