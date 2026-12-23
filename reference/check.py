"""The reference checker: `make test` runs it.

    python reference/check.py [DOCUMENT ...]

It checks, in order, and reports every problem it finds:

1. the model's own form: the schema is valid JSON Schema 2020-12, the rule
   catalog is well-formed, every catalog rule has a checker function and every
   checker function a rule, every expect names a catalog rule or a place in the
   schema (where the broken keyword is written, under $defs if it is reached
   through a $ref), and every rule has an invalid case or a noCase reason;
2. the conformance suite in tests/draft: valid cases report no problem,
   invalid cases report exactly what they expect, resolution cases resolve to
   what they expect;
3. each DOCUMENT given, such as a write-up: it reports no problem.

A document is checked against the schema first. If it passes, it is resolved
and the catalog's rules run on the resolved document. Exit status 0 means no
problem was found and 1 that at least one was; warnings don't fail.
"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path

import jsonschema

import rules as rule_functions
from load import LoadError, load
from resolve import resolve

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "reference"
SCHEMA = ROOT / "model/draft/schema/intent.schema.json"
CATALOG = ROOT / "model/draft/rules/rules.yaml"
CASES = ROOT / "tests/draft"
KINDS = ("valid", "invalid", "resolution")


def pointer(parts) -> str:
    """A JSON pointer from path parts."""
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)


def at_pointer(doc, ptr: str):
    """The value at ptr in doc; KeyError if there is none."""
    if ptr == "":
        return doc
    if not ptr.startswith("/"):
        raise KeyError(ptr)
    for token in ptr[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(doc, dict) and token in doc:
            doc = doc[token]
        elif isinstance(doc, list) and token.isdigit() and int(token) < len(doc):
            doc = doc[int(token)]
        else:
            raise KeyError(ptr)
    return doc


def locations(schema, at: str = "", found=None) -> dict:
    """Every subschema object in schema, by id, mapped to its JSON pointer."""
    found = {} if found is None else found
    if isinstance(schema, dict):
        found[id(schema)] = at
        items = schema.items()
    elif isinstance(schema, list):
        items = enumerate(schema)
    else:
        return found
    for key, value in items:
        locations(value, at + pointer([key]), found)
    return found


def function_name(rule_id: str) -> str:
    return rule_id.replace("-", "_")


@dataclass(frozen=True)
class Problem:
    """One problem a document reports: a schema path or a rule, at a pointer."""

    kind: str  # "schema" or "rule"
    name: str  # the schema path or the rule id
    at: str
    message: str = ""
    severity: str = "error"
    hint: str = ""

    @property
    def key(self):
        return (self.kind, self.name, self.at)

    def __str__(self):
        where = self.at or "(root)"
        if self.kind == "schema":
            return f"{where}: schema {self.name}: {self.message}"
        line = f"{where}: rule {self.name} ({self.severity}): {self.message}"
        return line + (f" Hint: {self.hint}" if self.hint else "")


class Checker:
    def __init__(self):
        self.failures: list[str] = []
        self.warnings: list[str] = []

    def fail(self, where: str, message: str):
        self.failures.append(f"{where}: {message}")

    def rel(self, path: Path) -> str:
        try:
            return str(path.resolve().relative_to(ROOT))
        except ValueError:
            return str(path)

    # 1. The model's own form

    def load_model(self) -> bool:
        try:
            self.schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
            jsonschema.Draft202012Validator.check_schema(self.schema)
        except (OSError, ValueError, jsonschema.SchemaError) as e:
            self.fail(self.rel(SCHEMA), f"not a valid JSON Schema: {e}")
            return False
        self.validator = jsonschema.Draft202012Validator(self.schema)
        self.locations = locations(self.schema)

        try:
            catalog = load(CATALOG)
        except LoadError as e:
            self.fail(self.rel(CATALOG), f"can't be loaded: {e}")
            return False
        meta = json.loads((REFERENCE / "catalog.schema.json").read_text(encoding="utf-8"))
        errors = list(jsonschema.Draft202012Validator(meta).iter_errors(catalog))
        for e in errors:
            self.fail(self.rel(CATALOG), f"{pointer(e.absolute_path) or '(root)'}: {e.message}")
        if errors:
            return False

        self.rules = {}
        for i, rule in enumerate(catalog["rules"]):
            if rule["id"] in self.rules:
                self.fail(self.rel(CATALOG), f"/rules/{i}: rule id {rule['id']} is used twice")
            self.rules[rule["id"]] = rule

        names = {function_name(r): r for r in self.rules}
        for rule_id, rule in self.rules.items():
            if not callable(getattr(rule_functions, function_name(rule_id), None)):
                self.fail("reference/rules.py", f"rule {rule_id} has no checker function {function_name(rule_id)}")
        for name, value in vars(rule_functions).items():
            if callable(value) and not name.startswith("_") and getattr(value, "__module__", None) == rule_functions.__name__ and name not in names:
                self.fail("reference/rules.py", f"function {name} is not a catalog rule; name a helper with a leading _")
        return True

    def load_cases(self):
        meta = json.loads((REFERENCE / "case.schema.json").read_text(encoding="utf-8"))
        case_validator = jsonschema.Draft202012Validator(meta)
        self.cases = []
        for kind in KINDS:
            for path in sorted((CASES / kind).glob("*")):
                if path.name.startswith(".") or path.is_dir():
                    continue
                where = self.rel(path)
                if path.suffix not in (".yaml", ".yml", ".json"):
                    self.fail(where, "a case is a .yaml, .yml or .json file")
                    continue
                try:
                    case = load(path)
                except LoadError as e:
                    self.fail(where, f"can't be loaded: {e}")
                    continue
                errors = list(case_validator.iter_errors(case))
                for e in errors:
                    self.fail(where, f"not a well-formed case: {pointer(e.absolute_path) or '(root)'}: {e.message}")
                if errors:
                    continue
                if (kind == "invalid") != ("expect" in case):
                    self.fail(where, "an invalid case has expect, and no other case does")
                    continue
                if (kind == "resolution") != ("resolved" in case):
                    self.fail(where, "a resolution case has resolved, and no other case does")
                    continue
                self.cases.append((kind, where, case))

    def check_expects(self):
        covered = set()
        for kind, where, case in self.cases:
            for i, e in enumerate(case.get("expect", [])):
                if "rule" in e:
                    if e["rule"] not in self.rules:
                        self.fail(where, f"/expect/{i}: no catalog rule {e['rule']}")
                    covered.add(e["rule"])
                else:
                    try:
                        at_pointer(self.schema, e["schema"])
                    except KeyError:
                        self.fail(where, f"/expect/{i}: no place {e['schema']} in the schema")
        for rule_id, rule in self.rules.items():
            if rule_id not in covered and "noCase" not in rule:
                self.fail(self.rel(CATALOG), f"rule {rule_id} has no invalid case and no noCase reason")
            if rule_id in covered and "noCase" in rule:
                self.fail(self.rel(CATALOG), f"rule {rule_id} has an invalid case; drop its noCase")

    # Checking one document

    def schema_path(self, e: jsonschema.ValidationError) -> str:
        """Where in the schema file the keyword e breaks is written.

        absolute_schema_path drops $ref, so a keyword reached through one would
        be named at a path that isn't in the file. e.schema is the very object
        that holds the keyword, so its location is the keyword's. A boolean
        subschema has no object to locate and keeps absolute_schema_path.
        """
        at = self.locations.get(id(e.schema)) if isinstance(e.schema, dict) else None
        if at is None or e.validator is None:
            return pointer(e.absolute_schema_path)
        return at + pointer([e.validator])

    def problems(self, document) -> list[Problem]:
        found = [
            Problem("schema", self.schema_path(e), pointer(e.absolute_path), e.message)
            for e in self.validator.iter_errors(document)
        ]
        if found:
            return found
        resolved = resolve(document)
        for rule_id, rule in self.rules.items():
            for at, message in getattr(rule_functions, function_name(rule_id))(resolved):
                found.append(Problem("rule", rule_id, at, message, rule["severity"], rule["hint"]))
        return found

    # 2. The suite

    def check_cases(self):
        for kind, where, case in self.cases:
            try:
                found = self.problems(case["document"])
            except Exception as e:  # a checker function that crashes fails the case
                self.fail(where, f"checking it crashed: {type(e).__name__}: {e}")
                continue
            if kind == "valid":
                for p in found:
                    self.fail(where, f"a valid case reports a problem: {p}")
            elif kind == "invalid":
                expected = {("rule", e["rule"], e["at"]) if "rule" in e else ("schema", e["schema"], e["at"]) for e in case["expect"]}
                got = {p.key: p for p in found}
                for k in sorted(expected - got.keys()):
                    self.fail(where, f"expected {k[0]} {k[1]} at {k[2] or '(root)'}, not reported")
                for k in sorted(got.keys() - expected):
                    self.fail(where, f"reports a problem it doesn't expect: {got[k]}")
            else:
                for p in found:
                    self.fail(where, f"a resolution case reports a problem: {p}")
                if not found and resolve(case["document"]) != case["resolved"]:
                    self.fail(where, "resolves to something other than resolved")

    # 3. Documents

    def check_document(self, path: Path):
        where = self.rel(path)
        try:
            document = load(path)
        except LoadError as e:
            self.fail(where, f"can't be loaded: {e}")
            return
        if not isinstance(document, dict):
            self.fail(where, "a document is a mapping")
            return
        try:
            found = self.problems(document)
        except Exception as e:  # a checker function that crashes fails the document
            self.fail(where, f"checking it crashed: {type(e).__name__}: {e}")
            return
        for p in found:
            (self.warnings if p.severity == "warning" else self.failures).append(f"{where}: {p}")

    def run(self, documents: list[Path]) -> int:
        if self.load_model():
            self.load_cases()
            self.check_expects()
            self.check_cases()
            for path in documents:
                self.check_document(path)
        for line in self.failures:
            print(line)
        for line in self.warnings:
            print(f"warning: {line}")
        print(f"{len(self.failures)} problem(s), {len(self.warnings)} warning(s)")
        return 1 if self.failures else 0


def main(argv: list[str]) -> int:
    return Checker().run([Path(a) for a in argv])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
