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

## Backup and recovery

The ledger is a regular local JSONL file. Its locks coordinate participating Ember processes, not external editors, sync clients, or file replacement. Keep the ledger pathname and its target stable throughout each operation. In particular, do not rename, unlink, replace, truncate, or restore the ledger (including through symlinks or another path) while an Ember command or API operation is in flight. A pinned event tip is not a filesystem transaction or a pathname lock; on Linux, open descriptors can continue referring to a displaced file ([open(2)](https://www.man7.org/linux/man-pages/man2/open.2.html), [flock(2)](https://www.man7.org/linux/man-pages/man2/flock.2%40%40man-pages.html)).

For a quiescent backup or recovery:

1. Stop new operations and wait for every outstanding operation to finish. Suspend any external process that may change the ledger.
2. Run `sols-ember verify lineage.jsonl`. Record the full **event tip** and event count independently of the ledger. A state tip alone does not identify the entire event history.
3. Copy the file byte-for-byte to a new backup path, without overwriting an existing backup. Run `sols-ember verify backup.jsonl` and compare the full event tip and count with the recorded values. Keep the verified backup separate and protected against modification.
4. To recover, preserve the current ledger and restore the chosen backup to a **new, unused** path. Verify the restored copy with software supporting every schema in that backup and compare its full event tip and count against the independently recorded values before choosing it for further use. An older valid backup can omit later events; do not silently substitute it for the latest history.

When byte-exact archive preservation matters, also record the SHA-256 digest of the quiescent original's raw file bytes (not its decoded JSON or event tip) independently. Compare that digest on the backup and restored copy **as well as** the verified event tip and count. Changes to line endings or JSON whitespace can preserve semantic history while changing the file bytes. For example, Python 3.11+ can compute a read-only raw digest using [`hashlib.file_digest`](https://docs.python.org/3.11/library/hashlib.html#hashlib.file_digest) on a file opened in binary mode. Neither digest authenticates a history if the independent record can also be replaced.

If an operation reports an I/O failure or is interrupted, do not blindly retry, truncate the file, or assume no bytes were written. Quiesce operations, preserve the available bytes, and verify the actual ledger against the independently recorded tip before deciding what to recover. A failed verification requires investigation or a known-good backup. The writer flushes appended bytes to the OS storage interface, but this is not a guarantee of transactional rollback, power-loss durability, or safe live backup/restore. Network and cloud-synced storage concurrency is outside the documented contract. Exported HTML is a view, not a ledger backup; always use a different output path.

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

