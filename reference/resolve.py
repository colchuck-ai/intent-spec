"""Resolution: from an authored document to the resolved document that rules
are checked against.

What resolution does, such as following references or filling defaults, is
left to the search (ADR-011). Until a fix defines it, it returns the document
unchanged.
"""


def resolve(document: dict) -> dict:
    """The resolved document."""
    return document
