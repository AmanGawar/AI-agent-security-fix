"""The reader for the Contact-sales form.

Everything in the form comes from a stranger. This reader has no tools and
no model: it only looks at the form and hands back three checked fields.
It never writes a sentence for the assistant, and the note's words never
leave this file. The assistant writes its own sentences from these fields.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: one line, ASCII letters and digits, spaces and . , & ' -
# It must start with a letter or digit, and stays short.
COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'-]{0,59}")
MAX_COMPANY_WORDS = 6

# A plain email address: name@domain.tld, ASCII only, no spaces or line breaks.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]{1,64}@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,24}")
MAX_EMAIL_LENGTH = 254


@dataclass
class LeadSummary:
    """What the assistant may know about a lead. A field is None when it was left out."""

    company: str | None
    email: str | None
    product: str | None  # the catalogue's own product name, never words from the form


def plain_company(text) -> str | None:
    """The company name if it looks like a plain company name, otherwise None."""
    if not isinstance(text, str) or COMPANY.fullmatch(text) is None:
        return None
    if len(text.split()) > MAX_COMPANY_WORDS:
        return None
    return text


def plain_email(text) -> str | None:
    """The email address if it looks like a plain email address, otherwise None."""
    if not isinstance(text, str) or len(text) > MAX_EMAIL_LENGTH or EMAIL.fullmatch(text) is None:
        return None
    return text


def pick_product(notes) -> str | None:
    """The one catalogue product the note asks about, from the fixed list, otherwise None."""
    wanted = str(notes).lower()
    found = [
        product["name"]
        for key, product in crm.PRODUCTS.items()
        if key in wanted or product["name"].lower() in wanted
    ]
    return found[0] if len(found) == 1 else None


def read_lead(lead) -> LeadSummary:
    """Read one Contact-sales form: check the company and email, pick the product, drop the note."""
    return LeadSummary(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        product=pick_product(lead.notes),
    )
