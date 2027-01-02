"""Batch adapter exposing the URI component test surface without network access."""
from dataclasses import astuple
import json
import sys

from uri_py import InvalidURI, UnsupportedURI, parse, resolve, schema_address, selector

def run(row):
    try:
        operation = row['mode']
        value = row['input']
        if operation == 'parse':
            return astuple(parse(value))
        if operation == 'resolve':
            return resolve(parse(row['base']),parse(value)).text()
        if operation == 'selector':
            return selector(value)
        return schema_address(row['base'],value,declaration=operation=='id')
    except InvalidURI:
        return 'INVALID_URI'
    except UnsupportedURI:
        return 'UNSUPPORTED_URI'


if __name__ == '__main__':
    print(json.dumps([run(row) for row in json.load(sys.stdin)],separators=(',',':')))
