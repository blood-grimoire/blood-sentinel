# Blood Sentinel — the spell

**Status:** Cast

## Purpose

The spell evaluates expected Hook observation windows: when a Hook should have fired, and whether the ledger shows that it did. Sentinel composes the outputs of Blood Hookscan (installation facts) and Blood Emission (emission facts), together with account-history facts — the `HookExecutions` in transaction metadata — within their proven scope. It is the last of the Batch D Ledger casts, and it stands or falls on composition discipline: a composed verdict must not claim more than its inputs prove.

## The law of this spell

Sentinel never signs. Sentinel never submits. The spell holds no keys and makes no network request. Its whole input is a windows file and a bounded set of evidence files produced by the spells and reads upstream of it.

## Stance

- **Stance:** Open — Local.
- **Declared capabilities:** this spell's own Fs reads of the named input files and Stdio. The package carries no dependencies.
- **Enforced restriction:** each input file is refused above 1,048,576 bytes (the house ceiling); at most 16 evidence files ride one run; a malformed window line names its line and exits 2; an evidence file that is neither a tx response, a Hookscan output, nor an Emission output refuses the run as `bad_evidence` — Sentinel never renders a verdict over evidence it could not classify whole.
- **Stated plainly:** the spell reads only the files named in its arguments. That is a discipline of this spell's code, stated in the open.

## Protocol

Usage: `blood_sentinel check <windows-file> <evidence...>`.

The windows file holds one window per line:

```
window <id> account=<a> hookhash=<H> from_ledger=<n> to_ledger=<n> expect=<fired|silent>
```

Verdicts — every verdict line names the input facts it rests on:

```
SENTINEL window=<id> account=<a> verdict=FIRED evidence=<txhash>@<ledger> result=<r> return="<text>" emissions=<n|unknown> claim=<holds|fails>
SENTINEL window=<id> account=<a> verdict=SILENT evidence=bracket <h1>@<l1>..<h2>@<l2> claim=<holds|fails>
SENTINEL window=<id> account=<a> verdict=UNPROVEN evidence=<what the evidence does and does not show> claim=unproven
SENTINEL_TOTAL fired=<n> silent=<n> unproven=<n>
```

Exit 0 when every claim holds or stands unproven; exit 1 when a verdict contradicts its window's claim; exit 2 on a malformed input or usage.

## The verdict rules, mechanically

- **FIRED** — at least one HookExecution fact in the evidence names the window's account and HookHash at a ledger inside the window. The verdict names that transaction, its ledger, the HookResult, the decoded return text, and the emission count joined from Emission output by `emit_parent`. When no Emission input rides the run, the count renders `emissions=unknown` and the verdict still stands on the execution fact alone — the line says which.
- **SILENT** — no matching execution inside the window, **and** the evidence brackets the window: one matching execution at a ledger before the window and one after it, over a Hookscan-proven installation. Anything weaker is not silence; it is an absence of evidence.
- **UNPROVEN** — everything else: no installation fact, no bracketing facts, no in-window facts. A window whose evidence is incomplete renders UNPROVEN, never FIRED or SILENT. UNPROVEN is the honest verdict, and this spell renders it without apology.

## The fixture windows

Four windows over the court's accounts, built from the hookcraft logs' known events, stand in `fixtures/windows.txt` and in the evidence:

- `ribcage-killswitch` — **FIRED**: the in-rules 5 XAH payment at ledger 15237871 rolled back with HookResult 2 and the return text "kill switch on" (log 0007).
- `s4-quiet-ledger` — **SILENT**: ledger 15234603, bracketed by the S4 Hook's executions at 15234602 and 15234604 (log 0005), over its Hookscan-proven installation.
- `pulse-unobserved` — **UNPROVEN**: the evidence holds Pulse's installation fact and no execution facts; the window renders UNPROVEN and names exactly that.
- `transfusion-split` — **FIRED** with `emissions=2` joined from Emission's output (log 0009).

## Limits

One judgement per run; each input bounded at 1,048,576 bytes; at most 16 evidence files. No network requests.

## Proof tier

**Composition tier: the spell's inputs are the outputs of Hookscan and Emission and recorded tx responses; the live proof rebuilds the whole evidence set live.** Receipts: `blood check` ok, `blood lint` 0 findings, `blood test` 6/6; `sentinel.py check` AGREE on all 6 cases — the four fixture windows (FIRED, SILENT, UNPROVEN, FIRED-with-emissions), the claim-fails case, three refusals, and the live rebuild: fresh node reads rendered by the cast Hookscan and Emission binaries, judged to the same three verdicts. Both of Sentinel's inputs cast with standing evidence in this same batch, so no input blocks this cast; had either stood held, this chapter would have held with it, and the UNPROVEN rule is the shape that honesty takes inside the spell itself.

## Communion battery

This spell speaks to COM-03 (destination policy), COM-06 (resource limits), COM-07 (response validation), and COM-11 (execution evidence). This chapter marks no COM gate passed. The battery stands 0/12 until a dedicated qualification run.
