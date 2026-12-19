"""Regression for overlength automatic braids; disposable lineages only."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

from sols_ember import core
from sols_ember.cli import main
from sols_ember.ledger import read_ledger, verify_ledger


class BraidReferenceTests(unittest.TestCase):
    def test_exact_quote_boundary_and_rng_consumption(self):
        for unit in ("x", "😀", "é"):
            for target in (1999, 2000, 2001):
                with self.subTest(unit=unit, target=target):
                    other = core.make_trait("y", "anchor", 99, 1, anchored=True)
                    overhead = len("Hold ‘’ while testing it through ‘’") + 1
                    first = core.make_trait(
                        unit * (target - overhead), "anchor", 100, 1, anchored=True
                    )
                    traits = [first, other] + [
                        core.make_trait(text, kind, heat, 2)
                        for text, kind, heat in core.SPARKS
                    ]
                    expected_rng = core.StableRng("a1" * 32)
                    parents = core._score_traits(traits, expected_rng, 0.25)[:2]
                    left, right = parents
                    self.assertEqual({left["id"], right["id"]}, {first["id"], other["id"]})
                    quoted = (
                        f"Hold ‘{left['text']}’ while testing it through "
                        f"‘{right['text']}’"
                    )
                    self.assertEqual(len(quoted), target)
                    expected_text = quoted if target <= 2000 else (
                        f"Braid by reference: hold {left['id']} while testing it "
                        f"through {right['id']} (full parent texts retained in lineage)."
                    )
                    expected = core.make_trait(
                        expected_text, "tension", round((left["heat"] + right["heat"]) / 2),
                        18, parents=(left["id"], right["id"])
                    )
                    actual_rng = core.StableRng("a1" * 32)
                    actual = core._available_spark(traits, actual_rng, 18)
                    self.assertEqual(actual, expected)
                    self.assertEqual(actual_rng.random(), expected_rng.random())

    def test_cli_reference_braid_preserves_ledger_and_progresses(self):
        def command(*args):
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = main(list(map(str, args)))
            self.assertEqual(status, 0, stderr.getvalue())
            return stdout.getvalue()

        for unit in ("x", "😀", "e\u0301"):
            for length in (1923, 2000):
                with self.subTest(unit=unit, length=length), tempfile.TemporaryDirectory() as tmp:
                    ledger = Path(tmp) / "lineage.jsonl"
                    command("init", ledger, "--seed", 0, "--hearth-size", 3)
                    original = next(t for t in read_ledger(ledger)[0]["generation"]["state"]["active"] if t["anchored"])
                    command("step", ledger, "--name", "Long anchor", "--pressure", 0.35,
                            "--add", unit * length, "--kind", "anchor", "--refuse", original["id"])
                    g1 = read_ledger(ledger)[-1]["generation"]
                    long = next(t for t in g1["state"]["active"] if t["id"] in g1["actions"]["new"])
                    self.assertEqual(len(long["text"]), length)
                    for index in range(2, 18):
                        command("step", ledger, "--name", f"G{index}", "--pressure", 0.35)
                    end = 18 if length == 1923 else 21
                    for index in range(18, end + 1):
                        before = ledger.read_bytes()
                        previous = read_ledger(ledger)[-1]["generation"]
                        preview = command("propose", ledger, "--name", f"G{index}", "--pressure", 0.35)
                        self.assertEqual(ledger.read_bytes(), before)
                        command("step", ledger, "--name", f"G{index}", "--pressure", 0.35)
                        self.assertTrue(ledger.read_bytes().startswith(before))
                        self.assertEqual(verify_ledger(ledger)["final_generation"], index)
                        current = read_ledger(ledger)[-1]["generation"]
                        self.assertIn(current["state_hash"], preview)
                        self.assertEqual(core.evolve(previous, **current["transition_inputs"]), current)
                        retained = current["state"]["active"] + current["state"]["ash"]
                        self.assertTrue(all(t in retained for t in previous["state"]["active"] + previous["state"]["ash"]))
                        if index == 18:
                            child = next(t for t in current["state"]["active"] if t["id"] in current["actions"]["new"])
                            self.assertEqual(child["parents"], sorted([original["id"], long["id"]]))
                            if length == 1923:
                                self.assertEqual(len(child["text"]), 2000)
                                self.assertTrue(child["text"].startswith("Hold ‘"))
                            else:
                                self.assertTrue(child["text"].startswith("Braid by reference:"))
                                self.assertIn(original["id"], child["text"])
                                self.assertIn(long["id"], child["text"])
                                self.assertIn(long, retained)
                                self.assertIn(original, retained)


if __name__ == "__main__":
    unittest.main()
