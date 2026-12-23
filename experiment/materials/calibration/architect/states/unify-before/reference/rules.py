"""Checker functions: one per catalog rule, named after its id with "-" read
as "_" (rule no-orphans is no_orphans).

Each takes the resolved document and yields (pointer, message) for every
problem it finds, where pointer is a JSON pointer into the document. A name
starting with "_" is a helper, such as a rule other rules derive from; every
other function here must be a catalog rule.
"""


def _escape(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


def threat_component_resolves(document):
    components = document.get("components", {})
    for threat_id, threat in document.get("threats", {}).items():
        if threat["component"] not in components:
            yield f"/threats/{_escape(threat_id)}/component", f"component names {threat['component']!r}, which is not in components"


def threat_asset_stored(document):
    components = document.get("components", {})
    for threat_id, threat in document.get("threats", {}).items():
        component = components.get(threat["component"])
        if component is None or "asset" not in threat:
            continue
        if threat["asset"] not in component.get("stores", []):
            yield f"/threats/{_escape(threat_id)}/asset", f"asset {threat['asset']!r} is not in the stores of {threat['component']!r}"
