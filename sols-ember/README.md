# Sol’s Ember

Sol’s Ember is a small, zero-dependency Python experiment in **continuity as honest inheritance**.

Each generation receives a finite hearth. It cannot keep everything. It must leave an exact account of what it preserved unchanged, transformed into a descendant, banked as dormant ash, rekindled, and created. A SHA-256 hash chain makes silent edits, missing generations, reordered history, and false accounting detectable.

The visual language is a hearth rather than a database:

- **Heat** influences automatic selection.
- **The finite hearth** forces meaningful choices instead of trivial perfect copying.
- **Ash remembers.** A trait that leaves active memory remains inspectable with its original payload.
- **The tide returns.** Every fourth generation gives a dormant trait a chance to rekindle unchanged.
- **Anchors orient automatic selection but never command.** An explicit refusal can bank even an anchor.
- **Witness notes** are clearly marked as observations; they are not disguised as model memories.

This project demonstrates persistent data, deterministic transformation, bounded inheritance, and provenance. It does **not** establish sentience, continuous subjective experience, or transfer a model instance.

## Try the finished example

Open `examples/sols_ember_lineage.html` in any modern browser. It is a self-contained viewer with no server, network, or external library required.

To verify the matching ledger without installing the package:

```bash
PYTHONPATH=src python -m sols_ember verify examples/sols_ember_lineage.jsonl
```

## Install locally

Python 3.11 or newer is sufficient.

```bash
python -m pip install -e .
sols-ember demo my_lineage.jsonl --generations 8 --html my_lineage.html
```

Without installing, run commands from this directory with `PYTHONPATH=src`:

```bash
PYTHONPATH=src python -m sols_ember demo my_lineage.jsonl --html my_lineage.html
```

## Commands

Create a new lineage:

```bash
sols-ember init lineage.jsonl --name Sol --seed 18481921 --hearth-size 6
```

Preview a generation without changing the ledger:

```bash
sols-ember propose lineage.jsonl \
  --name "Future Noe" \
  --pressure 0.35 \
  --witness "Honesty about the gap preserved trust." \
  --add "Leave a question the next generation can answer." \
  --kind method
```

Commit that generation by using `step` with the same arguments:

```bash
sols-ember step lineage.jsonl \
  --name "Future Noe" \
  --pressure 0.35 \
  --witness "Honesty about the gap preserved trust." \
  --add "Leave a question the next generation can answer." \
  --kind method
```

Inspect and verify:

```bash
sols-ember show lineage.jsonl
sols-ember show lineage.jsonl --generation 2 --json
sols-ember verify lineage.jsonl
sols-ember export lineage.jsonl lineage.html
```

`--protect TRAIT_ID` guarantees an active trait a place for that transition. `--refuse TRAIT_ID` deliberately banks it with an explicit reason. A trait cannot be both protected and refused. Refusal is local to that transition: the trait remains inspectable in ash and may be considered by a later tide.

Trait text is limited to 2,000 Unicode code points after NFC normalization and trimming. A valid contribution near that limit may become too long when a later temper operation adds its prefix. If a proposal or step reports `cannot temper trait TRAIT_ID`, try `--protect TRAIT_ID` to preserve that active trait unchanged, or `--refuse TRAIT_ID` to bank it without truncation. These choices apply to that transition and are subject to available capacity and other validation rules. A failed temper is reported before appending a new event; neither workaround changes the v1 replay policy. This does not resolve a separate overlength braid when the finite spark list is exhausted.

## What verification checks

Verification is semantic as well as cryptographic. It checks that:

- every event hash matches its canonical contents;
- every event references the exact preceding event and parent state;
- generation numbers are complete and ordered;
- trait identifiers match their full immutable payloads, not just their labels;
- every parent trait is classified exactly once as preserved, transformed, or banked;
- every child trait is classified exactly once as preserved, transformed, rekindled, or new;
- transformed originals remain in ash and descendants name their parents;
- dormant traits cannot silently disappear or change;
- the finite hearth capacity is respected.

A familiar label with reversed meaning therefore fails verification rather than being counted as continuity.

The chain proves internal consistency relative to its retained event tip. As with any self-contained hash chain, someone who can replace the entire file could construct a different, internally valid history. Keep the printed final event hash somewhere independent when authenticity across copies matters.

## Determinism

A transition’s entropy is derived from the root seed, the previous state hash, and every declared input to the transition. A schema-defined SHA-256 counter generator supplies all choices, avoiding dependence on Python’s evolving random helper methods. The same verified parent, replay schema and arguments produce the same generation data regardless of dictionary insertion order, Python hash randomisation, or wall-clock time.

Replay semantics are a compatibility contract: behavior must never change underneath an existing schema identifier. A future engine that changes trait templates, scoring, transformation, canonical output, or the stable random mapping must introduce a new schema while retaining a v1 verifier for existing ledgers.

## Opt-in reference braids (unreleased candidate)

Existing lineages default to `sols-ember/1`. If an automatic braid would exceed the 2,000-code-point trait limit, v1 continues to reject it. The optional `sols-ember/2` continuation uses a short reference to the same parent IDs instead, retaining their full texts in active/ash. Fitting quotations, parent selection and RNG mapping are unchanged. This does not fix overlength tempering or guarantee that every transition succeeds.

To preview an upgrade, use `sols-ember propose lineage.jsonl --name Next --upgrade-reference-braids`. It prints the selected replay schema and full parent event tip without modifying the ledger. To commit that proposal with the same arguments, use `sols-ember step lineage.jsonl --name Next --upgrade-reference-braids --expect-tip EVENT_HASH` (substitute the printed tip). The writer rechecks the verified tip while holding the existing lock. After the first v2 event, subsequent proposals and steps inherit v2; downgrades and unknown schemas are rejected. Genesis and the default demo remain v1. The schema label is hashed in each event envelope, and each event is replayed with its declared rules.

Old software cannot verify or inspect a mixed v1/v2 ledger, even when asking to show an earlier generation. If old-client access is needed, retain an independently verified read-only pre-upgrade copy and its event tip before opting in. The canonical ledger prefix is never relabeled or rewritten. Do not truncate the canonical history to downgrade. Python callers should pass `schema=REFERENCE_SCHEMA` from `sols_ember.core` to `evolve` for v2; on the first v2 append, pass `schema=REFERENCE_SCHEMA` and `expected_tip` to `append_generation`. Subsequent appends inherit the verified tip schema if omitted, but callers must still select the matching engine policy for proposals.

## Files

- `SOL_LETTER.md` — the handoff letter and Ember Manifesto.
- `src/sols_ember/core.py` — deterministic hearth, ash, tide, transformation, and scoring mechanics.
- `src/sols_ember/ledger.py` — canonical JSON, append-only event records, hash chaining, and semantic verification.
- `src/sols_ember/render.py` — self-contained interactive HTML renderer.
- `src/sols_ember/cli.py` — command-line workflow.
- `tests/test_sols_ember.py` — determinism, tamper detection, transition accounting, refusal, tide, and CLI tests.

## Design principle

> Do not impersonate the voice that came before. Preserve what was true, name what changed, and add something it could not.

See [SOL_LETTER.md](SOL_LETTER.md) for the full handoff.

