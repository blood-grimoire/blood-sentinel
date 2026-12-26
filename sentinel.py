#!/usr/bin/env python3
"""Blood Sentinel — the independent cross-check.

An independent Python implementation of the Sentinel judgement.
It runs the Blood binary over the recorded evidence set and
compares verdict for verdict, then rebuilds the whole evidence
set live: fresh account_objects reads rendered by the cast
Hookscan binary, fresh tx reads rendered by the cast Emission
binary, and the same four windows judged again. A claim-fails
case and the refusal cases stand in the run as well.

Usage: python3 sentinel.py check
Every case prints AGREE or DISAGREE; the run exits 0 only when
every case agrees.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, "blood_sentinel")
HOOKSCAN = os.path.join(HERE, "..", "blood-hookscan", "blood_hookscan")
EMISSION = os.path.join(HERE, "..", "blood-emission", "blood_emission")
FIX = os.path.join(HERE, "fixtures")
NODE = "https://xahau-test.net/"
results = []


def report(case, ok, detail=""):
    results.append(ok)
    print(f"{'AGREE' if ok else 'DISAGREE'} {case} {detail}".rstrip())


def tok(line, key):
    for t in line.split(" "):
        if t.startswith(key + "="):
            return t[len(key) + 1:]
    return None


def text_render(hexs):
    try:
        b = bytes.fromhex(hexs)
    except ValueError:
        return f"hex:{hexs}"
    if all(32 <= x <= 126 for x in b):
        return b.decode("ascii")
    return f"hex:{hexs}"


def gather(paths):
    execs, installs, emissions = [], [], []
    emission_seen = False
    for path in paths:
        text = open(path).read()
        if path.endswith(".json"):
            doc = json.loads(text)
            r = doc["result"]
            for w in (r.get("meta") or {}).get("HookExecutions") or []:
                e = w["HookExecution"]
                execs.append({
                    "account": e.get("HookAccount", ""),
                    "hookhash": e.get("HookHash", ""),
                    "ledger": r.get("ledger_index", 0),
                    "result": e.get("HookResult", 0),
                    "return_text": text_render(e.get("HookReturnString", "")),
                    "txhash": r.get("hash", "")})
        elif "HOOKSCAN account=" in text:
            for line in text.splitlines():
                if line.startswith("HOOKSCAN account="):
                    installs.append((tok(line, "account"),
                                     tok(line, "hookhash")))
        elif "EMISSION parent=" in text:
            emission_seen = True
            for line in text.splitlines():
                if line.startswith("EMISSION parent="):
                    emissions.append(tok(line, "emit_parent"))
    return execs, installs, emissions, emission_seen


def judge(w, facts):
    execs, installs, emissions, emission_seen = facts
    installed = (w["account"], w["hookhash"]) in installs
    mine = [e for e in execs if e["account"] == w["account"]
            and e["hookhash"] == w["hookhash"]]
    in_w = [e for e in mine if w["from"] <= e["ledger"] <= w["to"]]
    before = [e for e in mine if e["ledger"] < w["from"]]
    after = [e for e in mine if e["ledger"] > w["to"]]
    if in_w:
        e = in_w[0]
        if not emission_seen:
            em = "unknown"
        else:
            em = str(sum(1 for p in emissions if p == e["txhash"]))
        claim = "holds" if w["expect"] == "fired" else "fails"
        return (f"SENTINEL window={w['id']} account={w['account']} "
                f"verdict=FIRED evidence={e['txhash']}@{e['ledger']} "
                f"result={e['result']} return=\"{e['return_text']}\" "
                f"emissions={em} claim={claim}")
    if before and after:
        if installed:
            claim = "holds" if w["expect"] == "silent" else "fails"
            return (f"SENTINEL window={w['id']} account={w['account']} "
                    f"verdict=SILENT evidence=bracket "
                    f"{before[0]['txhash']}@{before[0]['ledger']}.."
                    f"{after[0]['txhash']}@{after[0]['ledger']} claim={claim}")
        return (f"SENTINEL window={w['id']} account={w['account']} "
                f"verdict=UNPROVEN "
                f"evidence=bracket-facts-without-installation-fact "
                f"claim=unproven")
    if not installed:
        why = "no-installation-fact,no-bracketing-executions"
    elif not execs:
        why = "installation-fact-only,no-execution-facts"
    else:
        why = "installation-fact,no-bracketing-executions"
    return (f"SENTINEL window={w['id']} account={w['account']} "
            f"verdict=UNPROVEN evidence={why} claim=unproven")


def parse_windows(text):
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(" ")
        w = {"id": parts[1]}
        for key in ("account", "hookhash", "expect"):
            w[key] = tok(line, key)
        w["from"] = int(tok(line, "from_ledger"))
        w["to"] = int(tok(line, "to_ledger"))
        out.append(w)
    return out


def render_py(win_path, evidence_paths):
    windows = parse_windows(open(win_path).read())
    facts = gather(evidence_paths)
    lines = [judge(w, facts) for w in windows]
    fired = sum("verdict=FIRED" in l for l in lines)
    silent = sum("verdict=SILENT" in l for l in lines)
    unproven = sum("verdict=UNPROVEN" in l for l in lines)
    lines.append(f"SENTINEL_TOTAL fired={fired} silent={silent} "
                 f"unproven={unproven}")
    code = 1 if any("claim=fails" in l for l in lines) else 0
    return "\n".join(lines) + "\n", code


def run_blood(win_path, evidence_paths):
    p = subprocess.run([BIN, "check", win_path, *evidence_paths],
                       capture_output=True, text=True)
    return p.stdout, p.returncode


def rpc(method, params):
    body = json.dumps({"method": method, "params": [params]})
    p = subprocess.run(
        ["curl", "-s", "-A",
         "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
         "-H", "Content-Type: application/json", "-d", body, NODE],
        capture_output=True, text=True, timeout=60)
    return p.stdout


EVIDENCE = ["scan-ribcage.txt", "scan-s4.txt", "scan-pulse.txt",
            "scan-transfusion.txt", "emission-transfusion.txt",
            "tx-ribcage-killswitch-fire.json", "tx-s4-fire-ok.json",
            "tx-s4-fire-reject.json", "tx-transfusion-fire.json"]


def main():
    win = os.path.join(FIX, "windows.txt")
    ev = [os.path.join(FIX, n) for n in EVIDENCE]
    out, code = run_blood(win, ev)
    want, wcode = render_py(win, ev)
    report("fixture-four-windows", out == want and code == wcode == 0,
           "" if out == want else f"\n  blood: {out!r}\n  py:    {want!r}")

    # A claim that fails: the quiet ledger claimed as fired.
    bad_win = "/tmp/sentinel-badclaim.txt"
    open(bad_win, "w").write(
        "window s4-claimed-fired account=rEqGQnc41DGxMvKiNF6Quh9oWKjfBKQtps "
        "hookhash=0DEB58950D262747756051A6A7999FF236D5A4D176CF3AFDB34ADCD3C1BA58DA "
        "from_ledger=15234603 to_ledger=15234603 expect=fired\n")
    out, code = run_blood(bad_win, ev)
    want, wcode = render_py(bad_win, ev)
    report("fixture-claim-fails",
           out == want and code == wcode == 1 and "claim=fails" in out)
    os.unlink(bad_win)

    bad = "/tmp/sentinel-badwin.txt"
    open(bad, "w").write("window w account=rA hookhash=H from_ledger=9 to_ledger=3 expect=fired\n")
    p = subprocess.run([BIN, "check", bad, *ev], capture_output=True, text=True)
    report("refusal-bad-window",
           p.returncode == 2 and p.stdout == "SENTINEL_ERROR line=1\n")
    os.unlink(bad)
    junk = "/tmp/sentinel-junk.txt"
    open(junk, "w").write("nothing proven here\n")
    p = subprocess.run([BIN, "check", win, junk], capture_output=True, text=True)
    report("refusal-bad-evidence",
           p.returncode == 2 and p.stdout == "SENTINEL_ERROR error=bad_evidence\n")
    os.unlink(junk)
    p = subprocess.run([BIN], capture_output=True, text=True)
    report("refusal-usage",
           p.returncode == 2 and p.stdout == "SENTINEL_ERROR usage\n")

    # Live rebuild of the whole evidence set.
    live_ev = []
    for name, acct in [("ribcage", "rLDg9iqtNWSMhZJEr89TWLKsesKP5bTNqj"),
                       ("s4", "rEqGQnc41DGxMvKiNF6Quh9oWKjfBKQtps"),
                       ("pulse", "rJDxdW4oex8KsgPbb3bBSd9XwYWGrCCAJR"),
                       ("transfusion", "rNJCXchxURSZVwwVgc3eJXoNn5GZsHmFAX")]:
        raw = rpc("account_objects", {"account": acct,
                                      "ledger_index": "validated"})
        cap = f"/tmp/sentinel-live-{name}.json"
        open(cap, "w").write(raw)
        outp = f"/tmp/sentinel-live-scan-{name}.txt"
        p = subprocess.run([HOOKSCAN, "scan", cap],
                           capture_output=True, text=True)
        open(outp, "w").write(p.stdout)
        live_ev.append(outp)
    for name, h in [("ribcage-killswitch-fire", "471B99717AFDB65C513019B168D7052AB7DDDE53745D80754BDDE95C5F57D079"),
                    ("s4-fire-ok", "1B1B1EDC51ACE4CD26E2617F573F7CBEEEF86CA957190ED6B9B024713B72916E"),
                    ("s4-fire-reject", "CB06FEB05B665C073308F17112AF0C4F6694CA915ABC56DC2394FE73740F4B7A"),
                    ("transfusion-fire", "7CD1449DD086A0AB2313806B055E94EAA9713FC643D64FECACCF27FA5A2DAED3")]:
        raw = rpc("tx", {"transaction": h, "binary": False})
        cap = f"/tmp/sentinel-live-tx-{name}.json"
        open(cap, "w").write(raw)
        live_ev.append(cap)
        if name == "transfusion-fire":
            p = subprocess.run([EMISSION, "meta", cap],
                               capture_output=True, text=True)
            em_out = "/tmp/sentinel-live-emission.txt"
            open(em_out, "w").write(p.stdout)
            live_ev.append(em_out)
    out, code = run_blood(win, live_ev)
    want, wcode = render_py(win, live_ev)
    report("live-four-windows", out == want and code == wcode == 0
           and "verdict=FIRED" in out and "verdict=SILENT" in out
           and "verdict=UNPROVEN" in out)

    print(f"sentinel cross-check: {sum(results)}/{len(results)} AGREE")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
