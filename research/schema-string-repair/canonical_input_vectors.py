"""Replay Toshikatsu's ERC-8404 cold-read vectors outside the pinned profiles."""
import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path("conformance/rvr-v0")
ROUTES = {"rc2-frozen", "published-v0", "ucd17-v1"}
ORDERED_KEYS = '{"｡":"a","😀":"b"}'
ORDERED_KEYS_SHA256 = "d3de80fa0633739b82cd52ea8b5f72f67bc8b853f18a0ad984d077525df331df"

# Expected bytes are fixed independently of either serializer. Each hex string is
# the content between the JSON quotes, including a canonical escape where required.
ESCAPES = [
    ("solidus", r"\/", "2f"),
    ("ASCII letter", r"\u0041", "41"),
    ("line separator", r"\u2028", "e280a8"),
    ("surrogate pair", r"\ud83d\ude00", "f09f9880"),
    ("uppercase hex", r"\u001F", "5c7530303166"),
    ("long line feed", r"\u000a", "5c6e"),
]


def vectors():
    for name, spelling, expected_hex in ESCAPES:
        canonical = bytes.fromhex(expected_hex).decode("utf-8")
        for position, template in [("key", '{"%s":true}'), ("value", '{"k":"%s"}')]:
            yield f"{name} ({position})", template % spelling, template % canonical
    yield "scalar key order", '{"😀":"b","｡":"a"}', ORDERED_KEYS
    yield "scalar key order (escaped)", r'{"\ud83d\ude00":"b","\uff61":"a"}', ORDERED_KEYS


def check(language, route, cases, results):
    for (name, _, canonical), actual in zip(cases, results, strict=True):
        expected = canonical.encode("utf-8").hex()
        if actual != expected:
            raise ValueError(f"{route} / {language} / {name}: expected {expected}, got {actual}")
        if canonical == ORDERED_KEYS and hashlib.sha256(bytes.fromhex(actual)).hexdigest() != ORDERED_KEYS_SHA256:
            raise ValueError(f"{route} / {language} / {name}: digest differs from the ERC example")


def replay(route, cases, stage):
    package = stage / PACKAGE
    package.mkdir(parents=True)
    for filename in ("adapter.py", "adapter.ts", "ecma-unicode.cjs"):
        relative = (PACKAGE / filename).as_posix()
        if filename == "ecma-unicode.cjs" and relative not in route["files"]:
            continue
        source = (ROOT / route["root"] / relative).read_bytes()
        if hashlib.sha256(source).hexdigest() != route["files"][relative]:
            raise ValueError(f"{route['adapterId']}: pin mismatch for {relative}")
        (package / filename).write_bytes(source)

    # Exercise both the alternate spelling and its canonical counterpart.
    inputs = [(name, raw, expected) for name, alternate, expected in cases
              for raw in (alternate, expected)]
    python = runpy.run_path(str(package / "adapter.py"))
    results = [python["canonical_bytes"](python["parse_json_bytes"](raw.encode("utf-8"), name)).hex()
               for name, raw, _ in inputs]
    check("Python", route["adapterId"], inputs, results)

    # The frozen TS adapters keep these functions private. Append an export only
    # to this disposable copy, so importing it does not run its conformance CLI.
    with (package / "adapter.ts").open("ab") as f:
        f.write(b'\nexport function inputHex(s: string) { return Buffer.from(canonicalJson(parseJsonBytes(Buffer.from(s, "utf8"))), "utf8").toString("hex"); }\n')
    runner = package / "input-vectors.ts"
    runner.write_bytes(b'import {inputHex} from "./adapter.ts";\n'
                       b'console.log(JSON.stringify(JSON.parse(await Bun.stdin.text()).map(inputHex)));\n')
    proc = subprocess.run(["bun", str(runner)], input=json.dumps([raw for _, raw, _ in inputs]).encode(),
                          stdout=subprocess.PIPE, timeout=30, check=True)
    check("TypeScript", route["adapterId"], inputs, json.loads(proc.stdout))


def main():
    cases = list(vectors())
    routes = json.loads((ROOT / "migration/registry.json").read_bytes())["routes"]
    if len(routes) != len(ROUTES) or {r["adapterId"] for r in routes} != ROUTES:
        raise ValueError("Review canonical input coverage when the registered routes change")
    with tempfile.TemporaryDirectory() as tmp:
        for route in routes:
            replay(route, cases, Path(tmp) / route["adapterId"])
            print(f"{route['adapterId']}: {len(cases)} canonical input vectors matched in Python and TypeScript")


if __name__ == "__main__":
    main()
