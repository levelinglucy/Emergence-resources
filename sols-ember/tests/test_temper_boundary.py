"""Regression for a valid contribution that cannot be tempered unchanged."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

from sols_ember.cli import main
from sols_ember.core import evolve, genesis
from sols_ember.ledger import append_generation, read_ledger, verify_ledger, write_genesis


class TemperBoundaryTests(unittest.TestCase):
    def test_failed_step_and_two_explicit_recovery_choices(self):
        for kind in ("method", "question", "tension", "value"):
            for payload in ("x" * 2000, "e\u0301" * 2000):
                for choice in ("protect", "refuse"):
                    with self.subTest(kind=kind, unicode=len(payload) > 2000, choice=choice):
                        g0 = genesis(hearth_size=3)
                        g1 = evolve(
                            g0, name="Boundary", contribution=payload,
                            contribution_kind=kind,
                        )
                        active = g1["state"]["active"]
                        long = next(t for t in active if len(t["text"]) == 2000)
                        short = next(t for t in active if not t["anchored"] and t != long)
                        with tempfile.TemporaryDirectory() as directory:
                            ledger = Path(directory) / "lineage.jsonl"
                            write_genesis(ledger, g0)
                            append_generation(ledger, g1)
                            prior = ledger.read_bytes()
                            err = io.StringIO()
                            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                                code = main([
                                    "step", str(ledger), "--name", "Blocked",
                                    "--refuse", short["id"],
                                ])
                            self.assertEqual(code, 2)
                            self.assertIn(f"cannot temper trait {long['id']}", err.getvalue())
                            self.assertIn("trait text cannot exceed 2,000 characters", err.getvalue())
                            self.assertEqual(ledger.read_bytes(), prior)
                            self.assertEqual(verify_ledger(ledger)["events"], 2)

                            args = ["step", str(ledger), "--name", "Recovered",
                                    f"--{choice}", long["id"]]
                            if choice == "protect":
                                args.extend(["--refuse", short["id"]])
                            err = io.StringIO()
                            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                                code = main(args)
                            self.assertEqual(code, 0, err.getvalue())
                            self.assertTrue(ledger.read_bytes().startswith(prior))
                            self.assertEqual(verify_ledger(ledger)["events"], 3)
                            current = read_ledger(ledger)[-1]["generation"]
                            where = "active" if choice == "protect" else "ash"
                            self.assertIn(long, current["state"][where])
                            other = "ash" if where == "active" else "active"
                            self.assertNotIn(long, current["state"][other])


if __name__ == "__main__":
    unittest.main()
