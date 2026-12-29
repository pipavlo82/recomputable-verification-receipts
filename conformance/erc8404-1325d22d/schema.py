"""Closed, local JSON Schema vocabulary for the pinned SHA256_EQUALS profile."""
from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from codec import Invalid, check, obj, text

DIALECT = "https://json-schema.org/draft/2020-12/schema"
BOOT = "148afeb484d3866c1caae82e574182c1b748dd461dfaeb1d8095ecf4905690c1"
# ECMAScript dot excludes four line terminators. Python dot excludes only LF.
# Map just the two approved pointer expressions. Keep all other patterns literal.
POINTER_PATTERNS = {
    r"^/.*$": r"^/[^\n\r\u2028\u2029]*$",
    r"^#(?:/.*)?$": r"^#(?:/[^\n\r\u2028\u2029]*)?$",
}
PATTERNS = {
    r"^[0-9a-f]{64}$", r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    r"^[^/\\:][^\\:]*$", *POINTER_PATTERNS,
    r"^(0|[1-9][0-9]*)$",
}
KEYS = set("$schema $id title description type const enum required properties "
           "additionalProperties items oneOf $ref $defs minItems minLength pattern".split())


class Unsupported(Exception):
    """A well-formed requirement is outside this implementation."""


def count(n: Any) -> int:
    check(type(n) is Decimal and n.is_finite() and n >= 0 and n == n.to_integral_value())
    # Every materializable array/string is shorter than this exact comparison bound.
    return int(min(n, Decimal(10**20)))


class Schema:
    """Discover all reachable local operands before validating any instance."""

    def __init__(self, root: dict, starts: list[str]):
        self.root = root
        self.unknown = False
        self.bad_constraint = False
        self.seen: set[int] = set()
        self.nodes = {s: self.lookup(s) for s in starts}
        for node in self.nodes.values():
            self.discover(node, set())
        if self.unknown:
            raise Unsupported("schema vocabulary")

    def lookup(self, pointer: str) -> dict:
        if pointer == "#":
            return self.root
        check(text(pointer) and pointer.startswith("#/$defs/"))
        key = pointer[8:]
        check(re.fullmatch("[a-zA-Z][a-zA-Z0-9._-]*", key))
        defs = self.root.get("$defs")
        check(obj(defs) and obj(defs.get(key)))
        return defs[key]

    def discover(self, node: dict, trail: set[int]) -> None:
        check(obj(node))
        ident = id(node)
        if ident in trail:
            self.unknown = True
            return
        if ident in self.seen:
            return
        self.seen.add(ident)
        trail = trail | {ident}
        if node.keys() - KEYS or (node is not self.root and ("$id" in node or "$schema" in node)):
            self.unknown = True
        if "$ref" in node:
            self.discover(self.lookup(node["$ref"]), trail)
        if "type" in node:
            check(node["type"] in ("array", "object", "string", "boolean", "null"))
        if "properties" in node:
            check(obj(node["properties"]))
            for child in node["properties"].values():
                self.discover(child, trail)
        if "items" in node:
            self.discover(node["items"], trail)
        if "oneOf" in node:
            check(type(node["oneOf"]) is list and node["oneOf"])
            for child in node["oneOf"]:
                self.discover(child, trail)
        if "additionalProperties" in node:
            check(type(node["additionalProperties"]) is bool)
        if "const" in node:
            check(type(node["const"]) is str)
        for key in ("enum", "required"):
            if key in node:
                values = node[key]
                check(type(values) is list and all(type(x) is str for x in values))
                check(len(set(values)) == len(values) and (key == "required" or values))
        for key in ("minItems", "minLength"):
            if key in node:
                try:
                    count(node[key])
                except Invalid:
                    self.bad_constraint = True
        if "pattern" in node:
            check(text(node["pattern"]))
            if node["pattern"] not in PATTERNS:
                self.unknown = True

    def accepts(self, data: Any, pointer: str = "#") -> bool:
        check(not self.bad_constraint)
        return self.matches(self.nodes[pointer], data)

    def matches(self, node: dict, data: Any) -> bool:
        if "$ref" in node and not self.matches(self.lookup(node["$ref"]), data):
            return False
        if "type" in node and type(data) is not {
            "string": str, "object": dict, "array": list, "boolean": bool, "null": type(None)
        }[node["type"]]:
            return False
        if "const" in node and data != node["const"]:
            return False
        if "enum" in node and data not in node["enum"]:
            return False
        if "oneOf" in node and sum(self.matches(s, data) for s in node["oneOf"]) != 1:
            return False
        if obj(data):
            props = node.get("properties", {})
            if not set(node.get("required", ())).issubset(data):
                return False
            if node.get("additionalProperties") is False and data.keys() - props.keys():
                return False
            if any(not self.matches(props[k], data[k]) for k in data.keys() & props.keys()):
                return False
        if type(data) is list:
            if "minItems" in node and len(data) < count(node["minItems"]):
                return False
            if "items" in node and not all(self.matches(node["items"], v) for v in data):
                return False
        if type(data) is str:
            if "minLength" in node and len(data) < count(node["minLength"]):
                return False
            if "pattern" in node:
                pattern = POINTER_PATTERNS.get(node["pattern"], node["pattern"])
                if re.fullmatch(pattern, data, re.ASCII) is None:
                    return False
        return True
