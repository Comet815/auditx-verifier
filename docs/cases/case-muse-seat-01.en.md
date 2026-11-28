# Case record: seat S-MUSE (`case-muse-seat-01`)

[中文](case-muse-seat-01.md) · **English**

On 2026-11-27 an external review seat, **S-MUSE**, signed a review case in AuditX's review
court, and a second party independently verified the package using only the seat's public key.
This record states exactly what was signed, how it was checked, and what the check does not cover.

## What happened

- **Case:** `case-muse-seat-01`, thread `blindtest-2026-11-27`
- **Seat:** S-MUSE, role `reviewer`, dimensions `logic` and `quality`, blind flag set.
  The seat's own declaration — `vendor=muse / model=muse-wonder-full / host_id=muse-linux` —
  is recorded by the engine as declared; the engine does not verify which model actually ran.
- **File under review:** `local_worker.py` — 179 lines, 6,417 bytes,
  `sha256:03399fabc60a5a4c10a9f951a970d0569b6e4fff13f4d144bd9a5c62aaab81ff`
- **Snapshot hash:** `sha256:011ead34d2d60fd3bcd27a7aee1ab610f9b3a6c79227fd1d99e29f0617d10788`
- **Ledger:** 20 events; phase `frozen`; release `reject`; remediation rounds started: 0
- **Findings:** 7, all sustained (4 MINOR, 3 INFO; 0 overruled, 0 retracted) —
  logic 4, quality 3, each with a file-and-line locator and a verbatim quote:
  F-001 `local_worker.py:84`, F-002 `:44`, F-003 `:92`, F-004 `:30`,
  F-005 `:150-151`, F-006 `:162`, F-007 `:124`
- **Handover:** `SCAN_DONE` checklists filed for both dimensions
  (logic 4 items, quality 4 items)

### Who produced the findings

The seven findings were **not authored by the seat in this round**. They were produced by
`auditx-ocr-bridge` from the seat's own earlier `ocr.json` scan; cross-chunk false positives were
filtered before submission, and the drop list is preserved inside the case — the fourth freeze
condition names it. The seat's act was to run the pipeline on its own machine and sign each event
with its own key.

That is a narrower claim than "an external reviewer reviewed this file", and it is the accurate one:
the seat signed and vouched for a prepared finding list. Producing findings independently is a
different exercise, and the seat can run the pipeline itself if it wants every link in its own hands.

### Why the release is `reject`

`reject` is the engine's rule, not a judgement call: a release of `pass` or `conditional` requires
every defect to be fixed first, so a case with unfixed findings freezes as `reject`.

No remediation round had started when this case froze (`rounds.current = 0`), so none of the
findings has been fixed yet. The freeze record lists the four conditions the producer would have to
satisfy before the case could move.

### One key signed the whole ledger

The case directory carries a single public key, and **all 20 events verify under it** — including
`CASE_OPEN`, the seven `VERDICT` events and `CASE_FROZEN`. In this trial the arbiter seat was driven
by the same kit on the same machine and signed with the same key, so `sustained` and
`0 overruled` record the engine's bookkeeping, not an adjudication by a second party.
Adjudication needs a second signing identity — that is the next round.

## How it was verified — by someone else, with only the public key

The verifier ran the package-external verifier V1–V11 on their own machine, holding only the case
directory's `pubkey.pem`. The seat's private key never left the seat's machine.

- **Public key:** Ed25519. Fingerprint = base32 of `sha256` over the raw 32-byte key, 52 characters:
  `VIDJSRCAHI5EBFIMVWCHKD674JQCSMJ5Y6QYHEKSRVFIAOUGS3DA`
  (shown truncated elsewhere as `SHA256:VIDJSRCAHI5EBFIMVWCHKD674JQCSMJ5`;
  this is a house convention, not the 43-character OpenSSH form).
  For reference, `sha256` of the `pubkey.pem` file itself is
  `ab7f371c1e6d5fb0dd83742e48cb18cc1ef41b47e0d79dccd05a637c8dfc6d17`.
- **V1–V10 passed on the first package**; all 20/20 event signatures verified.
- **V11 (evidence check) failed on the first package — correctly.** The manifest still carried an
  absolute root on the seat's machine (`/home/<user>/workspace/auditx-seat-trial/artifact`), so the
  reviewed file could not be resolved outside that machine and the snapshot hash could not be
  recomputed. This was a packaging bug in the seat kit — not in the verifier, and not in the seat's
  judgement. Evidence that cannot be reproduced is supposed to fail.
- **Fixed in a v2 package** (file copied inside `case-muse-seat-01/artifact/`, manifest switched to a
  relative root), the seat re-ran with the same key, and **V1–V11 all passed**: same snapshot hash,
  the same seven quoted snippets found in the source, and the same public key on both runs —
  one identity re-running, not a fresh identity. The two runs differ in event ids, timestamps and
  lease deadlines; the seven findings are byte-identical because the finding list was carried over
  rather than re-derived.
- A copy archived in the engine's `cases/muse-seat-01` passes the same V1–V11 verifier (exit 0).

## What this proves — and what it does not

It proves the mechanism: a seat can sign a ledger with its own key, and a second party can verify
the signatures, the evidence locators and the checklists from the public key alone, without trusting
the seat's word.

It does **not** prove the seat's judgement is right on every case. A wrong finding would be recorded
just as faithfully, and would have to be caught by cross-examination and arbitration — that is a
separate round.

It also does not prove:

- **that the findings were derived independently.** The list came from the bridge; the seat signed it.
- **that the cited lines are correct.** V11 checks that each quote exists in the reviewed file — not
  that it sits on the cited line, and not that it is sufficient to support its claim. The seven line
  numbers in this case were checked by hand against the source, by both sides, not by the verifier.
  F-004 is the clearest example of the gap: its quote is the single 10-character line `SYSTEM = (`,
  which is present at line 30 but on its own supports very little.
- **that the arbitration was independent.** The arbiter signed with the seat's key.

## Reproduce it

The case package is in this repository, at `examples/case-muse-seat-01/` — `findings.jsonl`,
`view.json`, `pubkey.pem` and the reviewed file. Nothing is held back: run the public verifier
against it with only the public key, or let CI do it, which runs V1–V11 on it on every push.

One caveat for anyone re-running it on a different machine: V11 accepts an absolute manifest root,
so a package can pass where it was built and fail everywhere else. Check `artifact.manifest.json`
first — a relative root is what makes the package portable.
