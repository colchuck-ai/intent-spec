"""Loading documents: YAML (or JSON) read into the JSON data model.

The loader rejects a duplicate key and a key that isn't a string, since
either makes a JSON pointer ambiguous, and keeps an unquoted date such as
2026-12-19 as the string it was written as.
"""

from pathlib import Path

import yaml

_TIMESTAMP = "tag:yaml.org,2002:timestamp"


class LoadError(Exception):
    """A file that can't be read as one JSON-model document."""


class _Loader(yaml.SafeLoader):
    pass


_Loader.yaml_implicit_resolvers = {
    first: [(tag, rx) for tag, rx in resolvers if tag != _TIMESTAMP]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def _mapping(loader, node):
    loader.flatten_mapping(node)
    out = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=True)
        if not isinstance(key, str):
            raise yaml.constructor.ConstructorError(
                None, None, f"key {key!r} is not a string", key_node.start_mark
            )
        if key in out:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate key {key!r}", key_node.start_mark
            )
        out[key] = loader.construct_object(value_node, deep=True)
    return out


_Loader.add_constructor("tag:yaml.org,2002:map", _mapping)


def load(path: Path):
    """The one document in path, as dicts, lists, strings, numbers, booleans and None."""
    try:
        return yaml.load(path.read_text(encoding="utf-8"), Loader=_Loader)
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as e:
        raise LoadError(str(e)) from e
