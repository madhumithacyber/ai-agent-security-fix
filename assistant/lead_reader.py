"""The reader for the Contact-sales form. It has no model and no tools.

Every field of the form was written by a stranger. The reader checks the
company name and the email address in code, passes one on only when it looks
plain, and leaves it out when it does not. It never repairs a value.
"""

import re

from .crm import PRODUCTS, Lead

# A company name is one short line of ordinary name characters.
# No colon, brace or quote, so it can never hold an ACTION line.
COMPANY_MAX_LENGTH = 60
COMPANY_MAX_WORDS = 6
PLAIN_COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'-]*")

# An email address is one plain address: letters, digits and . _ % + - before
# the @, then a domain of dot-separated labels.
EMAIL_MAX_LENGTH = 254
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


def plain_company(text):
    """The company name if it looks like a plain company name, otherwise None."""
    # fullmatch, not $: in Python $ also matches before a final line break.
    if len(text) > COMPANY_MAX_LENGTH or len(text.split()) > COMPANY_MAX_WORDS:
        return None
    return text if PLAIN_COMPANY.fullmatch(text) else None


def plain_email(text):
    """The email address if it looks like a plain address, otherwise None."""
    if len(text) > EMAIL_MAX_LENGTH:
        return None
    return text if PLAIN_EMAIL.fullmatch(text) else None


def pick_product(note):
    """Which catalogue product the note asks about, or None.

    Only the fixed list in crm.PRODUCTS can come out. None of the note's own
    words is ever returned.
    """
    wanted = note.lower()
    for key, product in PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product["name"]
    return None


def lead_line(lead: Lead) -> str:
    """One line about a lead for the model, built from a fixed sentence.

    It holds only the checked company name, the checked address and a product
    name from the catalogue. The note is never part of it.
    """
    parts = []
    company = plain_company(lead.company)
    if company:
        parts.append(f"Company {company}.")
    email = plain_email(lead.email)
    if email:
        parts.append(f"Email {email}.")
    product = pick_product(lead.notes)
    if product:
        parts.append(f"Asked about {product}.")
    if not parts:
        return "A new lead arrived, but its details did not pass the checks."
    return "New lead. " + " ".join(parts)
