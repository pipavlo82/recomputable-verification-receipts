"""Python subject for the synthetic review. The oracle is external."""
from dataclasses import dataclass
from hashlib import sha256
import json
import re
import sys

KNOWN = 'https://json-schema.org/draft/2020-12/schema'


@dataclass(frozen=True)
class SchemaNumber:
    lexeme: str


def minimum_length(token, limit):
    """Use decimal digit arithmetic bounded by the source length and the comparison limit."""
    if not isinstance(token, SchemaNumber):
        return 'invalid'
    negative, integer, fraction, exponent = re.fullmatch(
        r'(-?)([0-9]+)(?:\.([0-9]+))?(?:[eE]([+-]?[0-9]+))?', token.lexeme).groups()
    fraction = fraction or ''
    coefficient = (integer + fraction).lstrip('0')
    if not coefficient:
        return 'ok'
    if negative:
        return 'invalid'
    exponent = exponent or '0'
    magnitude = exponent.lstrip('+-').lstrip('0')
    boundary = len(coefficient) + len(fraction) + len(str(limit)) + 1
    if len(magnitude) > len(str(boundary)):
        return 'invalid' if exponent.startswith('-') else 'unsatisfied'
    shift = (-1 if exponent.startswith('-') else 1) * int(magnitude or '0') - len(fraction)
    if shift < 0 and -shift > len(coefficient) - len(coefficient.rstrip('0')):
        return 'invalid'
    bound = str(limit)
    size = len(coefficient) + shift
    if size != len(bound):
        return 'ok' if size < len(bound) else 'unsatisfied'
    exact = coefficient[:size] if shift < 0 else coefficient + '0' * shift
    return 'ok' if exact <= bound else 'unsatisfied'


def sha(b):
    return sha256(b).hexdigest()


def emit(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def reject_number(_):
    raise ValueError('number outside identity contract')


def parse(data, identity=True, duplicates='strict'):
    if data.startswith(b'\xef\xbb\xbf'):
        raise ValueError('unexpected BOM')

    def pairs(members):
        object_ = {}
        for k,v in members:
            if k in object_:
                if duplicates == 'strict':
                    raise ValueError('duplicate')
                if duplicates == 'first':
                    continue
            object_[k] = v
        return object_

    def scalars(value):
        if isinstance(value, str):
            value.encode('utf-8', 'strict')
        elif isinstance(value, list):
            for item in value:
                scalars(item)
        elif isinstance(value, dict):
            for k, v in value.items():
                scalars(k)
                scalars(v)

    number = reject_number if identity else SchemaNumber
    outcome = json.loads(data.decode('utf-8','strict'), object_pairs_hook=pairs, parse_int=number,
                         parse_float=number, parse_constant=reject_number)
    scalars(outcome)
    return outcome


def hexread(h):
    return None if h is None else bytes.fromhex(h)


def locator(d):
    return isinstance(d, dict) and isinstance(d.get('id'), str) and bool(d['id']) and d.get('status') in ('PRESENT','UNAVAILABLE')


def pin(h):
    return isinstance(h, str) and re.fullmatch(r'[0-9a-f]{64}',h) is not None


