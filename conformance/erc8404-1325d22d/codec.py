"""Exact RVR values. Raw schema numbers never enter the identity serializer."""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from decimal import Decimal, InvalidOperation
from typing import Any

HEX = re.compile(r"[a-f0-9]{64}")
UINT = re.compile(r"0|[1-9][0-9]*")


class Invalid(ValueError):
    """Input outside the closed format supported by this adapter."""


def check(ok: object, message: str = "invalid input") -> None:
    if not ok:
        raise Invalid(message)


def obj(value: Any, keys: str | None = None) -> bool:
    return type(value) is dict and (keys is None or set(value) == set(keys.split()))


def text(value: Any) -> bool:
    return type(value) is str and bool(value)


def digest(value: Any) -> bool:
    return text(value) and HEX.fullmatch(value) is not None


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def unb64(value: Any) -> bytes:
    check(type(value) is str, "base64 type")
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise Invalid("base64 syntax") from exc
    check(b64(raw) == value, "non-canonical base64")
    return raw


def _unique(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        check(key not in result, "duplicate decoded member")
        result[key] = value
    return result


def _number(_: str) -> None:
    raise Invalid("number outside identity domain")


def _walk(value: Any, numeric: bool, depth: int = 0) -> None:
    if depth > 96:
        raise Invalid("JSON nesting limit")
    if value is None or type(value) is bool:
        return
    if type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise Invalid("non-scalar string") from exc
    elif obj(value):
        for key, child in value.items():
            check(type(key) is str)
            _walk(key, numeric, depth + 1)
            _walk(child, numeric, depth + 1)
    elif type(value) is list:
        for item in value:
            _walk(item, numeric, depth + 1)
    else:
        check(numeric and type(value) is Decimal and value.is_finite(), "not RVR JSON")


def parse(raw: bytes, *, numeric: bool = False) -> Any:
    check(type(raw) is bytes and not raw.startswith(b"\xef\xbb\xbf"), "raw JSON framing")
    number = Decimal if numeric else _number
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                           parse_float=number, parse_int=number, parse_constant=_number)
    except (UnicodeError, json.JSONDecodeError, RecursionError, InvalidOperation) as exc:
        raise Invalid("JSON ingress") from exc
    _walk(value, numeric)
    return value


def canon(value: Any) -> bytes:
    _walk(value, False)
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def identity(value: Any) -> str:
    return sha(canon(value))
