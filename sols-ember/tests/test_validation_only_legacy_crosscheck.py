"""Validation-only cross-version probe; do not merge the fixture branch.

Legacy modules are exact Git blobs from cdb1557078ecfc300afe60f2b9daae3f35e12ab0.
No network, shared user data, or production ledger is used.
"""
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from legacy_v1 import cli as old_cli, ledger as old_ledger
from sols_ember import cli as new_cli, ledger as new_ledger

EXPECTED_BLOBS = {
    "__init__.py": "73e74e19df89eb7bdf830e84e203e7da63e2c132",
    "core.py": "c59acfa75755dc33371e319fdbca1af43211c4b6",
    "ledger.py": "af9db6fe91f1e73e149938da753257baad8e67cb",
    "cli.py": "a2abf2c56fc2efbb83fcae06a3e54f8040ede6cf",
    "render.py": "6d9aa052f63a2938c6f745de38d1dd1eb267a48c"
}

class LegacyCrosscheck(unittest.TestCase):
    def command(self, cli, *args, status=0, error=None):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            result = cli.main(list(map(str, args)))
        self.assertEqual(result, status, err.getvalue())
        if error is not None:
            self.assertIn(error, err.getvalue())
        return out.getvalue()

    def test_exact_legacy_fixture_blobs(self):
        for name, expected in EXPECTED_BLOBS.items():
            raw = (Path(__file__).parent / "legacy_v1" / name).read_bytes()
            actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            self.assertEqual(actual, expected)
        self.assertNotEqual(old_cli.__file__, new_cli.__file__)

    def assert_old_refuses(self, path):
        before = path.read_bytes()
        for args in (("verify", path), ("show", path, "--generation", 0, "--json"),
                     ("step", path, "--name", "Legacy must refuse")):
            self.command(old_cli, *args, status=2, error="unsupported schema")
            self.assertEqual(path.read_bytes(), before)

    def test_early_opt_in_has_same_payload_but_distinct_event_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, saved = (Path(tmp) / n for n in ("legacy.jsonl", "new.jsonl", "prefix.jsonl"))
            self.command(old_cli, "init", a, "--seed", 0, "--hearth-size", 3)
            self.command(new_cli, "init", b, "--seed", 0, "--hearth-size", 3)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            self.command(old_cli, "step", a, "--name", "Shared v1")
            self.command(new_cli, "step", b, "--name", "Shared v1")
            prefix = a.read_bytes()
            self.assertEqual(prefix, b.read_bytes())
            saved.write_bytes(prefix)
            tip = old_ledger.read_ledger(a)[-1]["hash"]
            self.command(old_cli, "step", a, "--name", "Ordinary")
            preview = self.command(new_cli, "propose", b, "--name", "Ordinary",
                                   "--upgrade-reference-braids")
            self.assertIn(tip, preview)
            self.assertEqual(b.read_bytes(), prefix)
            self.command(new_cli, "step", b, "--name", "Ordinary", "--upgrade-reference-braids",
                         "--expect-tip", tip)
            self.assertTrue(b.read_bytes().startswith(prefix))
            av, bv = old_ledger.read_ledger(a)[-1], new_ledger.read_ledger(b)[-1]
            self.assertEqual(av["generation"], bv["generation"])
            self.assertNotEqual(av["hash"], bv["hash"])
            self.assertEqual(av["schema"], "sols-ember/1")
            self.assertEqual(bv["schema"], "sols-ember/2")
            self.assertEqual(json.loads(self.command(old_cli, "show", a, "--json")),
                             json.loads(self.command(new_cli, "show", b, "--json")))
            self.command(old_cli, "verify", a)
            self.command(new_cli, "verify", a)
            self.command(new_cli, "verify", b)
            self.assert_old_refuses(b)
            before = b.read_bytes()
            self.command(new_cli, "step", b, "--name", "Stale", "--expect-tip", tip,
                         status=2, error="tip")
            self.assertEqual(b.read_bytes(), before)
            self.command(new_cli, "step", b, "--name", "Inherits v2", "--expect-tip", bv["hash"])
            self.assertEqual(new_ledger.read_ledger(b)[-1]["schema"], "sols-ember/2")
            self.assert_old_refuses(b)
            self.command(old_cli, "verify", saved)
            self.assertEqual(saved.read_bytes(), prefix)

    def test_late_upgrade_preserves_exact_legacy_prefix(self):
        for unit in ("x", "e\u0301"):
            with self.subTest(unit=unit), tempfile.TemporaryDirectory() as tmp:
                a, b = (Path(tmp) / n for n in ("legacy.jsonl", "new.jsonl"))
                for cli, path in ((old_cli, a), (new_cli, b)):
                    self.command(cli, "init", path, "--seed", 0, "--hearth-size", 3)
                    anchor = next(t for t in old_ledger.read_ledger(path)[0]["generation"]["state"]["active"] if t["anchored"])
                    self.command(cli, "step", path, "--name", "Long anchor", "--pressure", "0.35",
                                 "--add", unit * 2000, "--kind", "anchor", "--refuse", anchor["id"])
                self.assertEqual(a.read_bytes(), b.read_bytes())
                for generation in range(2, 18):
                    for cli, path in ((old_cli, a), (new_cli, b)):
                        self.command(cli, "step", path, "--name", f"G{generation}", "--pressure", "0.35")
                    self.assertEqual(a.read_bytes(), b.read_bytes())
                prefix = a.read_bytes()
                tip = old_ledger.read_ledger(a)[-1]["hash"]
                for cli, path in ((old_cli, a), (new_cli, b)):
                    self.command(cli, "step", path, "--name", "G18", "--pressure", "0.35",
                                 status=2, error="2,000 characters")
                    self.assertEqual(path.read_bytes(), prefix)
                self.command(new_cli, "step", b, "--name", "G18", "--pressure", "0.35",
                             "--upgrade-reference-braids", "--expect-tip", tip)
                for generation in (19, 20, 21):
                    self.command(new_cli, "step", b, "--name", f"G{generation}", "--pressure", "0.35")
                self.assertTrue(b.read_bytes().startswith(prefix))
                self.assertEqual(new_ledger.verify_ledger(b)["final_generation"], 21)
                self.assert_old_refuses(b)
                self.command(old_cli, "verify", a)
                self.command(new_cli, "verify", a)
                self.assertEqual(a.read_bytes(), prefix)
