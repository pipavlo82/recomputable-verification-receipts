import importlib.util
import json
from pathlib import Path
import sys

package, fixtures = map(Path, sys.argv[1:])
spec = importlib.util.spec_from_file_location("snapshot", package / "adapter.py")
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)
schema = adapter.load_json(package / "rvr.schema.json")
profile = adapter.load_json(package / "verification-profile.json")
rows = []
for vector in json.loads(fixtures.read_bytes()):
    case = adapter.parse_json_bytes(vector["wire"].encode(), "case")
    try:
        bundle = adapter.make_bundle(case, profile, adapter.canonical_digest(profile), schema)
        rows.append(dict(id=vector["id"], status=bundle["receipt"]["outcome"], receipt=bundle["receipt"]))
    except adapter.GateRejection as exc:
        if exc.reason_code != "rvr.gate.schema_invalid" or not str(exc).startswith("evidence set:"):
            raise
        rows.append(dict(id=vector["id"], status=exc.reason_code))
print(json.dumps(rows))
