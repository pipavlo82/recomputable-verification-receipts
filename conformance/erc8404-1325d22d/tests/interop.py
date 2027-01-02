"""Real subprocesses, temporary packages and independent byte oracles. No installed modules."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from cases import ALPHA, HERE, PKG, PROFILE, SCHEMA, SPEC, Case, deepcopy, encode, json
from extra import statement

BUN = shutil.which("bun")
if not BUN:
    raise SystemExit("Bun is required for the TypeScript checks.")
PY = [sys.executable, "-I", "-B", "-S"]
CLI = (PY + [str(HERE / "adapter.py")], [BUN, str(HERE / "adapter.ts")])
WORKERS = (PY + [str(HERE / "tests/probe.py")], [BUN, str(HERE / "tests/probe.ts")])


def call(cmd, raw=b"", *, cwd=HERE, refuse=False):
    child = subprocess.run(cmd, input=raw, capture_output=True, cwd=cwd, timeout=120)
    if refuse:
        if child.returncode == 0 or child.stdout:
            raise AssertionError("Incomplete request produced a report")
    elif child.returncode or child.stderr:
        raise AssertionError(f"{Path(cmd[0]).name} failed: {child.returncode} {child.stderr[:500]!r}")
    return child.stdout


def check_cli(reports):
    issued = [ALPHA, statement(b"abc")[0], statement(None)[0], statement(b"", "zero")[0]]
    names = ("base", "abc", "U1", "zero-length")
    with tempfile.TemporaryDirectory(prefix="rvr-ordered-") as temp:
        work = Path(temp)
        package = work / "separate package"
        shutil.copytree(PKG, package)
        root_arg = ["--package", package.name]
        for cmd in CLI:
            call(cmd + ["--check"], cwd=work)
            for stem, expected in [("alpha","base"),("missing","issue14-late"),("late","A3")]:
                file = HERE / "examples" / (stem + ".json")
                report = call(cmd + root_arg + ["--verify", str(file)], cwd=work)
                assert report == reports[expected] == file.with_suffix(".expected.json").read_bytes()[:-1]
            for bad in (b"{", b'{"candidate":{},"candidate":{}}'):
                call(cmd + ["--verify", "-", *root_arg], bad, cwd=work, refuse=True)
            call(cmd + ["--issue", "-", *root_arg], encode(Case("bad").no_payload().c), cwd=work, refuse=True)
        for name, req in zip(names, issued):
            py, ts = [call(cmd + ["--issue", "-", *root_arg], encode(req["candidate"]), cwd=work) for cmd in CLI]
            assert py == ts == encode(req), name
            for verifier, producer in zip(CLI, (ts, py)):
                assert call(verifier + ["--verify", "-", *root_arg], producer, cwd=work) == reports[name]

        def assert_report(raw, name):
            for cmd in CLI:
                actual = call(cmd + ["--verify", "-", *root_arg], raw, cwd=work)
                assert actual == reports[name], (name, cmd[0])

        # GitSerge-crypto's #14 replay keeps the contradictory request fixed across both runs.
        conflict = deepcopy(ALPHA)
        conflict["receipt"]["outcome"] = "REFUTED"
        request = encode(conflict)
        spec = package / SPEC
        spec.unlink()
        assert_report(request, "issue14-spec")
        shutil.copyfile(PKG / SPEC, spec)
        assert_report(request, "C4-restored")

        conflict["candidate"]["payloadsBase64"] = {}
        assert_report(encode(conflict), "issue14")

        dependency = package / SCHEMA
        saved = dependency.read_bytes()
        dependency.unlink()
        def assert_diag(want, request=ALPHA):
            for cmd in CLI:
                raw = call(cmd + ["--verify", "-", *root_arg], encode(request), cwd=work)
                assert json.loads(raw)["diagnostic"]["reason"] == want
        assert_diag("DEPENDENCY_UNAVAILABLE")
        dependency.write_bytes(saved + b"\n")
        assert_diag("DEPENDENCY_DIGEST_MISMATCH")
        dependency.unlink()
        outside = work / "outside.json"
        outside.write_bytes(saved)
        try:
            dependency.symlink_to(outside)
        except (OSError, NotImplementedError):
            link = "unavailable"
        else:
            assert_diag("DEPENDENCY_UNAVAILABLE")
            dependency.unlink()
            link = "verified"
        dependency.write_bytes(saved)
        assert_diag("IDENTICAL")
        legacy = deepcopy(ALPHA)
        legacy["receipt"]["verificationProfileDigest"] = (
            "51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948")
        assert_diag("SELECTED_PROFILE_DIGEST_MISMATCH", legacy)
        no_switch = dict(ALPHA, localProfile=legacy["receipt"]["verificationProfileDigest"])
        assert_diag("CLOSURE_INVALID", no_switch)
        (package / PROFILE).unlink()
        assert_diag("MANIFEST_UNAVAILABLE")
    return {"issuePairs":len(issued), "oppositeRuntimeVerifications":len(issued) * 2,
            "pathEscapeViaFileSymlink":link, "incompleteRequestsRefused":4}


def legacy_gate():
    """Run the unmodified historical adapters when a full sibling v0 tree is present."""
    legacy = HERE.parent / "rvr-v0"
    root = HERE.parent.parent
    if not legacy.exists():
        raise SystemExit("Historical profile directory missing")
    profile = legacy / PROFILE
    assert profile.is_file()
    from cases import sha
    paths = [p for p in legacy.iterdir() if p.is_file()]
    paths.append(root / "docs/spec/RECOMPUTABLE_VERIFICATION_RECEIPTS_V0.md")
    rows = sorted(p.relative_to(root).as_posix() + "\t" + sha(p.read_bytes()) + "\n" for p in paths)
    assert sha("".join(rows).encode()) == "bc6e4cf0db31a6d8266a47771e28bdd928cb154d4b274d35deb25e8590787f93"
    assert sha(encode(json.loads(profile.read_bytes()))) == (
        "51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948")
    runs = []
    for cmd in (PY + [str(legacy / "adapter.py")], [BUN, str(legacy / "adapter.ts")]):
        out = call(cmd + ["--check"], cwd=root)
        runs.append(json.loads(out))
    with tempfile.TemporaryDirectory(prefix="rvr-legacy-") as temp:
        pkg = Path(temp)
        shutil.copytree(legacy, pkg / "conformance" / "rvr-v0")
        legacy_spec = Path("docs/spec/RECOMPUTABLE_VERIFICATION_RECEIPTS_V0.md")
        (pkg / legacy_spec).parent.mkdir(parents=True)
        shutil.copyfile(root / legacy_spec, pkg / legacy_spec)
        shutil.copyfile(profile, pkg / PROFILE)
        request = deepcopy(ALPHA)
        from cases import VECTORS
        request["receipt"] = VECTORS["publishedV0Receipt"]
        for cmd in CLI:
            out = json.loads(call(cmd + ["--verify","-","--package",str(pkg)], encode(request)))
            assert out["diagnostic"] == {"reason":"PROFILE_UNSUPPORTED","step":"4"}
            assert out["observation"]["recomputationStatus"] == "CANNOT_RECOMPUTE"
            assert out["observation"]["evaluationPerformed"] is False
    return {"state":"passed", "historicChecks":len(runs), "automaticUpgrade":"refused by both"}
