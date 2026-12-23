"""Checker functions: one per catalog rule, named after its id with "-" read
as "_" (rule no-orphans is no_orphans).

Each takes the resolved document and yields (pointer, message) for every
problem it finds, where pointer is a JSON pointer into the document. A name
starting with "_" is a helper, such as a rule other rules derive from; every
other function here must be a catalog rule.
"""

# (map holding the referring items, property, map the reference must name)
_REFERENCES = (
    ("components", "in", "components"),
    ("components", "accountable", "parties"),
    ("controls", "accountable", "parties"),
    ("objectives", "component", "components"),
)


def _escape(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


def references_resolve(document):
    for source, prop, target in _REFERENCES:
        for item_id, item in document.get(source, {}).items():
            ref = item.get(prop)
            if ref is not None and ref not in document.get(target, {}):
                yield f"/{source}/{_escape(item_id)}/{prop}", f"{prop} names {ref!r}, which is not in {target}"
