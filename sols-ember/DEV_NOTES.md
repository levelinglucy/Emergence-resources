# Sol's Ember development

Goal: preserve verified lineage records and v1 deterministic replay while maintaining the original finite-hearth model. No subjective-continuity claim is made.

## Unreleased — JSONL record framing

[PR #11](https://github.com/levelinglucy/Emergence-resources/pull/11) is the integration and exact-revision validation record. Python's `splitlines()` recognises Unicode NEL, line separator and paragraph separator as record boundaries even when they occur inside valid JSON string payloads. The writer uses unescaped Unicode by design, so a valid witness can make the ledger unreadable. A second case: a valid JSONL final record lacking a trailing LF can be verified, but appending without a separator produces two concatenated JSON objects.

Decision: split text at newline framing, retaining existing universal-newline input handling, and remove only the one empty trailing segment corresponding to a final newline. Inside the existing exclusive lock, read the last byte and prepend an LF to the append if needed. Open the append descriptor in binary mode where supported, so a legacy bare-CR tip is completed as CRLF without Windows CRT text-mode double translation ([Python os.open documentation](https://docs.python.org/3.12/library/os.html#os.open)). Existing bytes, event hashes, schema, canonical JSON, generation mechanics, example ledger, and lock protocol otherwise remain unchanged. Accept CRLF, legacy bare CR and a valid unterminated final record; continue rejecting blank records.

Acceptance: actual writer/reader/verification for U+0085, U+2028, U+2029 inside a witness; exact prior-byte preservation and valid two-event ledger after an unterminated tip; CRLF and bare-CR compatibility; binary-open flag contract; existing semantic replay, concurrency and tamper tests; verify the committed eight-generation example. A dedicated sparse-checkout Python 3.11/3.12 CI workflow runs the package's own tests, without changing the existing image regressions.

Next: inspect red and candidate hosted logs and only integrate after current branch/review requirements and checks permit. Unreleased. No iPhone/Windows, concurrent noncooperating writers, hostile path swaps or crash-durability guarantee; the change does not make an append transaction atomic or authenticate a whole replacement ledger.

## Unreleased — generation navigation

The standalone viewer formerly replaced every generation button on each selection, including reselecting the current generation. Preserve the immutable embedded list's button elements and listeners; update only the active class and aria-current marker. This retains keyboard focus without moving it programmatically. Ledger contents, export escaping, generation mechanics and orbit layout are unchanged.

Acceptance: initial last-generation selection, exactly one active/current button, repeated Enter/Space activation, stable button identity and focus, and Tab reaching the next button. An opt-in real-browser check is in `tests/browser_navigation_check.py` (see its module docstring; Playwright and Chromium are development-only requirements). The standard dependency-free test suite remains unchanged. Candidate: draft, unmerged/unreleased; full browser check and independent review remain required. This is not a screen-reader or general accessibility conformance claim.

## Unreleased — selected event identity

The viewer's state hash prefix does not uniquely identify an event or replay policy. Display the selected event's schema and full envelope hash alongside the existing state prefix, not a global tip label. Use textContent and allow wrapping of the full digest with min-width: 0, max-width: 100% and overflow-wrap: anywhere (https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/overflow-wrap). No change to ledger validation, payload escaping, replay, or export format; the display is not independent browser verification.

Acceptance: exact selected signature on initial and historical selections, stable keyboard navigation, signature-local reflow at 320/375/768/1180 CSS px and 16/32px root font sizes, verified v1 fixtures and an explicitly requested mixed-schema fixture when tested with PR #18. Draft candidate; browser and independent review required for this new revision; no full-page reflow or mobile/AT conformance claim. Prior focus-only evidence remains tied to its predecessor.
