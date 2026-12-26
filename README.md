# blood-sentinel

<p align="center"><img src="assets/logo.png" width="280"></p>

**Status: ✅ CAST** — built and verified 2026-12-25 (Batch D.3).
**Stance:** Open — Local. **Capabilities:** this spell's own `Fs` reads of the named input files and `Stdio`. No dependencies, no network.
**Writing:** the Ledger writing. Sentinel speaks to COM-03, COM-06, COM-07, and COM-11. No COM gate is marked passed by this chapter; the battery stands 0/12.

Evaluate expected Hook observation windows: when a Hook should have fired, and whether the ledger shows that it did. Sentinel composes Blood Hookscan's output (installation facts) and Blood Emission's output (emission facts) with the `HookExecutions` in transaction metadata. The composition discipline is the spell: a composed verdict must not claim more than its inputs prove — every verdict line names the input facts it rests on, and a window whose evidence is incomplete renders **UNPROVEN**, never FIRED or SILENT. **The spell never signs. The spell never submits.**

## Protocol

```
$ blood_sentinel check fixtures/windows.txt <evidence files>
SENTINEL window=ribcage-killswitch account=rLDg9iqtNWSMhZJEr89TWLKsesKP5bTNqj verdict=FIRED evidence=471B99717AFDB65C513019B168D7052AB7DDDE53745D80754BDDE95C5F57D079@15237871 result=2 return="kill switch on" emissions=0 claim=holds
SENTINEL window=s4-quiet-ledger account=rEqGQnc41DGxMvKiNF6Quh9oWKjfBKQtps verdict=SILENT evidence=bracket 1B1B1EDC51ACE4CD26E2617F573F7CBEEEF86CA957190ED6B9B024713B72916E@15234602..CB06FEB05B665C073308F17112AF0C4F6694CA915ABC56DC2394FE73740F4B7A@15234604 claim=holds
SENTINEL window=pulse-unobserved account=rJDxdW4oex8KsgPbb3bBSd9XwYWGrCCAJR verdict=UNPROVEN evidence=installation-fact,no-bracketing-executions claim=unproven
SENTINEL window=transfusion-split account=rNJCXchxURSZVwwVgc3eJXoNn5GZsHmFAX verdict=FIRED evidence=7CD1449DD086A0AB2313806B055E94EAA9713FC643D64FECACCF27FA5A2DAED3@15238372 result=3 return="split sent" emissions=2 claim=holds
SENTINEL_TOTAL fired=2 silent=1 unproven=1
```

FIRED requires an in-window HookExecution fact. SILENT requires bracketing executions over a proven installation. Everything else is UNPROVEN. The full rules stand in [SPELL.md](SPELL.md).

## Proof tier

**Composition tier.** The live proof rebuilds the whole evidence set from fresh node reads — Hookscan and Emission renders by the cast upstream binaries — and judges the same four windows to the same verdicts.

## Caller

`sentinel.py` is the independent cross-check. It ports the judgement to Python, runs the Blood binary over the recorded evidence (four windows, a claim-fails case, and the refusals), then rebuilds the evidence set live and judges again.

- `python3 sentinel.py check` — every line must read AGREE

## Receipts (2026-12-25, cast 0.1.0)

- `blood check` ok · `blood lint` 0 findings · `blood test` **6/6**
- Binary: `blood_sentinel`, 271,064 bytes, native ELF
- Cross-check: `sentinel.py check` — **AGREE 6/6**: the four fixture windows, the claim-fails case, 3 refusals, and the live evidence rebuild — the three window verdicts differing correctly (FIRED / SILENT / UNPROVEN)

## The law

Blood is an early pre-alpha language. Nothing in this org touches keys, payments, or production systems. Every spell declares its reach in its own source, and the compiler enforces the declaration. A manifest describes intent. Only the compiler, the execution environment, and independent tests enforce it.

*Agents bound by Blood.*
