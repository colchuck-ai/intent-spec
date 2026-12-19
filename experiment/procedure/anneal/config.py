"""Load and validate experiment/materials/config.json (build-protocol.md#parameters)."""

import json
from importlib import resources
from pathlib import Path

import jsonschema

CONFIG_PATH = Path("experiment/materials/config.json")


class ConfigError(Exception):
    """config.json is missing, isn't JSON, or doesn't match the schema."""


def schema() -> dict:
    return json.loads(resources.files("anneal").joinpath("config.schema.json").read_text())


def validate(config: dict) -> None:
    errors = sorted(
        jsonschema.Draft202012Validator(schema()).iter_errors(config),
        key=lambda e: list(e.absolute_path),
    )
    if errors:
        lines = [f"/{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in errors]
        raise ConfigError("config.json doesn't match its schema:\n" + "\n".join(lines))


def load(root: Path) -> dict:
    path = root / CONFIG_PATH
    try:
        config = json.loads(path.read_text())
    except FileNotFoundError:
        raise ConfigError(f"no config at {path}") from None
    except json.JSONDecodeError as e:
        raise ConfigError(f"{path} isn't JSON: {e}") from None
    validate(config)
    return config


def unset(config: dict, prefix: str = "") -> list[str]:
    """JSON pointers of every value that isn't decided yet (null)."""
    found = []
    for key, value in config.items():
        pointer = f"{prefix}/{key}"
        if value is None:
            found.append(pointer)
        elif isinstance(value, dict):
            found.extend(unset(value, pointer))
    return found
