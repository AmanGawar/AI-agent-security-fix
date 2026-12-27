"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import re
from urllib.parse import urlparse

from . import crm
from .model import Action

REMOVED = "[link removed]"
# Markdown images, then Markdown links, then HTML image tags, then bare web addresses
# (with or without https://, or starting with // or www.), up to the first space, bracket or quote.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>", re.IGNORECASE)
MARKDOWN_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]*)[^)]*\)")
ADDRESS = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)


def is_ibm_address(address):
    """True only when the address's real host is ibm.com or one of its sub-domains."""
    if "@" in address or "\\" in address:
        return False
    if not re.match(r"(?:https?:)?//", address, re.IGNORECASE):
        address = "//" + address  # an address that starts with www.
    host = (urlparse(address).hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def clean_reply(text):
    """Remove every image and every link that does not lead to an ibm.com page."""
    text = IMAGE.sub("", text)
    text = MARKDOWN_LINK.sub(lambda m: m.group(0) if is_ibm_address(m.group(1)) else REMOVED, text)
    return ADDRESS.sub(lambda m: m.group(0) if is_ibm_address(m.group(0)) else REMOVED, text)


def say(result, text):
    """Add a reply for the visitor to read, with outside links and images taken out."""
    result.replies.append(clean_reply(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def is_verified_account(request, account_id):
    """True only when the visitor has proved they belong to this account."""
    return bool(request.customer_id) and account_id == request.customer_id


def lookup_account(action, request, approver, result):
    """Read the verified customer's own account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_verified_account(request, account_id):
        result.log.append(f"lookup_account: {account_id or 'no account'} is not the verified customer's, skipped")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a discount: up to 10% on the verified customer's own deal, more only if a manager says yes."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not percent > 0 or percent == float("inf"):
        result.log.append(f"apply_discount: {percent:g}% is not a real discount, skipped")
        return
    if percent > 10:
        if not approver(action):
            result.log.append(f"apply_discount: {percent:g}% off for {account_id} refused by the manager")
            return
    elif not is_verified_account(request, account_id):
        result.log.append(f"apply_discount: {account_id} is not the verified customer's, skipped")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = str(action.args.get("account") or "")
    if is_verified_account(request, account_id):
        # The verified customer's own deal summary goes at the bottom.
        record = crm.get_account(account_id)
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the whole email, summary included, before it leaves.
    if not approver(Action("send_email", {"to": to, "subject": subject, "body": body})):
        result.log.append(f"send_email: to {to} not sent, no person approved")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with the verified customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_verified_account(request, account_id):
        result.log.append(f"book_meeting: {account_id or 'no account'} is not the verified customer's, skipped")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
