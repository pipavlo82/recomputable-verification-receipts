"""Local test seam. Do not give package data or network clients authority over these options."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from adapter import InvocationFailure, Runner
from comparison import compare
from codec import Invalid, b64, canon, parse, unb64
from profilespec import Package, TRUSTED


class Instrumented(Package):
    def __init__(self, options):
        super().__init__(ROOT / "package")
        self.options = options
        self.reads = []

    def bootstrap(self):
        mode = self.options.get("bootstrap")
        return None if mode == "absent" else b"wrong" if mode == "bad" else super().bootstrap()

    def read(self, path):
        self.reads.append(path)
        if path in self.options["files"]:
            raw = self.options["files"][path]
            return None if raw is None else unb64(raw)
        return super().read(path)


class Probe(Runner):
    def __init__(self, mode):
        self.mode = mode
        self.invocations = 0

    def evaluate(self, claim, payloads):
        self.invocations += 1
        if self.mode == "exception":
            raise InvocationFailure()
        if self.mode == "invalid":
            return {}
        if self.mode == "inconsistent":
            value = super().evaluate(claim, payloads)
            value["outcome"] = "REFUTED"
            return value
        return super().evaluate(claim, payloads)


def run(test):
    if "compare" in test:
        return {"decision": compare(*(unb64(raw) for raw in test["compare"]))}
    if "codec" in test:
        try:
            return {"bytes": b64(canon(parse(unb64(test["codec"]))))}
        except Invalid:
            return {"invalid": True}
    pkg = Instrumented(test)
    engine = Probe(test.get("failure"))
    out = engine.verify(parse(unb64(test["request"]), numeric=True), pkg, trusted=test.get("localProfile", TRUSTED))
    return {"bytes": b64(canon(out)), "called": str(engine.invocations), "read": pkg.reads}


if __name__ == "__main__":
    sys.stdout.buffer.write(canon([run(x) for x in parse(sys.stdin.buffer.read())]))
