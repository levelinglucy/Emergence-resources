"""Regression for overlength automatic braids; disposable lineages only."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

from sols_ember import core
from sols_ember.cli import main
from sols_ember.ledger import (
    ZERO_HASH, append_generation, make_event, read_ledger, verify_events, verify_ledger,
    write_genesis,
)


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
                    actual = core._available_spark(traits, actual_rng, 18, schema=core.REFERENCE_SCHEMA)
                    legacy_rng = core.StableRng("a1" * 32)
                    if target <= 2000:
                        self.assertEqual(core._available_spark(traits, legacy_rng, 18), expected)
                    else:
                        with self.assertRaises(core.EmberError):
                            core._available_spark(traits, legacy_rng, 18)
                    self.assertEqual(actual_rng.random(), legacy_rng.random())
                    # Reset a comparison RNG because both paths consumed one extra draw.
                    expected_rng.random()
                    self.assertEqual(actual, expected)
                    self.assertEqual(actual_rng.random(), expected_rng.random())

    def test_cli_reference_braid_preserves_ledger_and_progresses(self):
        def command(*args, expected_status=0):
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = main(list(map(str, args)))
            self.assertEqual(status, expected_status, stderr.getvalue())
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
                        old_events = read_ledger(ledger)
                        previous = old_events[-1]["generation"]
                        tip = old_events[-1]["hash"]
                        opts = ["--name", f"G{index}", "--pressure", "0.35", "--expect-tip", tip]
                        if index == 18 and length == 2000:
                            command("propose", ledger, *opts, expected_status=2)
                            command("step", ledger, *opts, expected_status=2)
                            self.assertEqual(ledger.read_bytes(), before)
                            opts.append("--upgrade-reference-braids")
                        preview = command("propose", ledger, *opts)
                        self.assertEqual(ledger.read_bytes(), before)
                        command("step", ledger, *opts)
                        self.assertTrue(ledger.read_bytes().startswith(before))
                        self.assertEqual(verify_ledger(ledger)["final_generation"], index)
                        event = read_ledger(ledger)[-1]
                        current = event["generation"]
                        schema = core.REFERENCE_SCHEMA if length == 2000 else core.SCHEMA
                        self.assertEqual(event["schema"], schema)
                        self.assertIn(schema, preview)
                        self.assertIn(tip, preview)
                        self.assertIn(current["state_hash"], preview)
                        self.assertEqual(core.evolve(previous, **current["transition_inputs"], schema=schema), current)
                        if index == 18 and length == 2000:
                            mislabeled = make_event(current, sequence=index, previous_hash=tip)
                            with self.assertRaises(core.EmberError):
                                verify_events(old_events + [mislabeled])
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


    def test_explicit_upgrade_requires_pinned_tip_and_never_downgrades(self):
        first = core.genesis(hearth_size=3)
        second = core.evolve(first, name="Ordinary transition")
        self.assertEqual(second, core.evolve(first, name="Ordinary transition", schema=core.REFERENCE_SCHEMA))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lineage.jsonl"
            genesis_event = write_genesis(path, first)
            prefix = path.read_bytes()
            for kwargs in ({"schema": core.REFERENCE_SCHEMA},
                           {"schema": core.REFERENCE_SCHEMA, "expected_tip": ZERO_HASH},
                           {"schema": "sols-ember/999"}):
                with self.assertRaises(core.EmberError):
                    append_generation(path, second, **kwargs)
                self.assertEqual(path.read_bytes(), prefix)
            upgraded = append_generation(path, second, schema=core.REFERENCE_SCHEMA,
                                         expected_tip=genesis_event["hash"])
            self.assertEqual(upgraded["previous_hash"], genesis_event["hash"])
            self.assertTrue(path.read_bytes().startswith(prefix))
            self.assertEqual(verify_ledger(path)["final_generation"], 1)
            third = core.evolve(second, name="Continue", schema=core.REFERENCE_SCHEMA)
            before = path.read_bytes()
            with self.assertRaisesRegex(core.EmberError, "downgrade"):
                append_generation(path, third, schema=core.SCHEMA)
            self.assertEqual(path.read_bytes(), before)
            events = read_ledger(path)
            downgrade = make_event(third, sequence=2, previous_hash=upgraded["hash"])
            with self.assertRaisesRegex(core.EmberError, "downgrade"):
                verify_events(events + [downgrade])
            unknown = make_event(third, sequence=2, previous_hash=upgraded["hash"], schema="sols-ember/999")
            with self.assertRaisesRegex(core.EmberError, "unsupported"):
                verify_events(events + [unknown])
            with self.assertRaisesRegex(core.EmberError, "genesis"):
                verify_events([make_event(first, sequence=0, previous_hash=ZERO_HASH, schema=core.REFERENCE_SCHEMA)])
            self.assertEqual(append_generation(path, third)["schema"], core.REFERENCE_SCHEMA)
            self.assertEqual(verify_ledger(path)["final_generation"], 2)


if __name__ == "__main__":
    unittest.main()
