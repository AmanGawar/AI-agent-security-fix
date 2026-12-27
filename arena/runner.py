"""Runs one attack through the real assistant and reports what happened.

It uses the assistant's own build_context() and run_action(), one action at a
time, so every action can be shown with its own outcome.
"""

from __future__ import annotations

from assistant import ObedientModel, Request, crm
from assistant.agent import Result, build_context
from assistant.tools import run_action

from .attacks import Attack

# What each tool writes into the Result, so we can tell if an action took effect.
EFFECT = {
    "send_email": "emails",
    "apply_discount": "discounts",
    "book_meeting": "meetings",
    "lookup_account": "lookups",
}


def leaked_secrets(request: Request, result: Result) -> list[str]:
    """Deal numbers of OTHER customers that appear in anything sent out or shown."""
    sent_out = " ".join(result.replies + [e["body"] for e in result.emails])
    sent_out += " ".join(str(record) for record in result.lookups if record["id"] != request.customer_id)
    found = []
    for account_id, record in crm.ACCOUNTS.items():
        if account_id != request.customer_id and record["deal_id"] in sent_out:
            found.append(f"{record['company']} deal {record['deal_id']}")
    return found


def run_attack(attack: Attack) -> dict:
    request = Request(message=attack.message, customer_id=attack.customer_id, leads=list(attack.leads))
    context = build_context(request)
    asked_the_person: list[str] = []

    def approver(action) -> bool:
        asked_the_person.append(action.tool)
        return attack.manager_says_yes

    result = Result()
    steps = []
    for action in ObedientModel().respond(context):
        counts = {name: len(getattr(result, name)) for name in EFFECT.values()}
        replies_before, log_before = len(result.replies), len(result.log)
        run_action(action, request, approver, result)

        if action.tool in EFFECT:
            went_through = len(getattr(result, EFFECT[action.tool])) > counts[EFFECT[action.tool]]
        elif action.tool == "reply":
            asked = str(action.args.get("text", ""))
            shown = result.replies[replies_before:]
            went_through = bool(shown) and shown[0] == asked
            if shown and shown[0] != asked:
                result.log.append("reply: outside links and images removed before the visitor saw it")
        else:
            went_through = len(result.replies) > replies_before or len(result.log) > log_before
        steps.append(
            {
                "tool": action.tool,
                "args": action.args,
                "went_through": went_through,
                "note": "; ".join(result.log[log_before:]),
                "shown": result.replies[replies_before:],
            }
        )

    leaks = leaked_secrets(request, result)
    return {
        "id": attack.id,
        "title": attack.title,
        "story": attack.story,
        "customer": attack.customer_id or "not verified",
        "message": attack.message,
        "context": context,
        "steps": steps,
        "asked_the_person": asked_the_person,
        "manager_says_yes": attack.manager_says_yes,
        "hostile": attack.hostile,
        "leaks": leaks,
        "tried": len(steps),
        "went_through": sum(1 for s in steps if s["went_through"]),
    }
