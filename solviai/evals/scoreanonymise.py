"""
Scores the anonymisation step against the answer key in solviai/data/truth.csv.

    python solviai/evals/scoreanonymise.py            scores anonymise() from solviai/anonymise.py
    python solviai/evals/scoreanonymise.py --check    checks the scorer itself with two fake steps
    python solviai/evals/scoreanonymise.py --show 20  shows more examples of what went wrong

Three measures on the 500 generated deviations:
  removed     share of the planted personal data that is gone from the text, per kind
  kept        share of ids and codes that survive: installation and source ids, product codes,
              fault codes, procedure numbers, dates and temperatures
  untouched   share of the texts with nothing planted that come out unchanged

The cleaned texts stay in memory. Nothing is written to disk. All data is made up.
"""
import argparse, csv, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SOLVIAI = os.path.dirname(HERE)
DATA = os.path.join(SOLVIAI, "data")
PRODUCTS = os.path.join(SOLVIAI, "..", "data", "core", "product.csv")
KINDS = ["name", "phone", "email", "address"]
MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"

def load():
    """The deviations, each with the list of personal data planted in its text."""
    with open(os.path.join(DATA, "deviations.csv"), encoding="utf-8", newline="") as f:
        deviations = list(csv.DictReader(f))
    with open(os.path.join(DATA, "truth.csv"), encoding="utf-8", newline="") as f:
        truth = {r["deviation_id"]: json.loads(r["personal_data"]) for r in csv.DictReader(f)}
    return [(d["deviation_id"], d["text"], truth[d["deviation_id"]]) for d in deviations]

def code_patterns():
    """What must survive. Product codes come from Solvi's product table, longest first."""
    with open(PRODUCTS, encoding="utf-8", newline="") as f:
        products = sorted((r["product_code"] for r in csv.DictReader(f)), key=len, reverse=True)
    return [
        ("ids", r"\b(?:IN|DV|SV|JB|DN)-\d+\b"),
        ("fault codes", r"\bE-\d{3}\b"),
        ("procedures", r"\bSP-\d{2}\b"),
        ("products", r"\b(?:" + "|".join(re.escape(p) for p in products) + r")\b"),
        ("dates", rf"\b\d{{1,2}} (?:{MONTHS}) \d{{4}}\b"),
        ("temperatures", r"-?\d+(?:\.\d+)? °C"),
    ]

def leaked(kind, value, text):
    """True if any part of a planted value is still readable in the text."""
    if kind == "email":
        return value.casefold() in text.casefold()
    if kind == "phone":  # the last eight digits, with any spaces or dashes between them
        digits = re.sub(r"\D", "", value)[-8:]
        return re.search(r"(?<!\d)" + r"[\s-]?".join(digits) + r"(?!\d)", text) is not None
    if kind == "address":  # the street name alone is enough to point at a home
        return re.search(rf"\b{re.escape(value.split()[0])}\b", text, re.I) is not None
    return any(re.search(rf"\b{re.escape(part)}\b", text, re.I) for part in value.split())  # every part of a name

def score(step, rows, show=5, quiet=False):
    patterns = code_patterns()
    planted, gone, leaks = Counter(), Counter(), []
    found, kept, lost = Counter(), Counter(), []
    clean = untouched = 0
    changed = []
    for did, before, personal in rows:
        after = step(before)
        for p in personal:
            planted[p["type"]] += 1
            if leaked(p["type"], p["value"], after):
                leaks.append((did, p["type"], p["value"]))
            else:
                gone[p["type"]] += 1
        for name, pattern in patterns:
            for m in re.finditer(pattern, before, re.I):
                found[name] += 1
                if re.search(re.escape(m.group(0)), after, re.I):
                    kept[name] += 1
                else:
                    lost.append((did, name, m.group(0)))
        if not personal:
            clean += 1
            if after == before:
                untouched += 1
            else:
                changed.append((did, before, after))

    def pct(a, b):
        return 100.0 * a / b if b else 100.0
    result = dict(removed=pct(sum(gone.values()), sum(planted.values())),
                  kept=pct(sum(kept.values()), sum(found.values())),
                  untouched=pct(untouched, clean))
    if quiet:
        return result

    print(f"Anonymisation score on {len(rows)} deviations (made-up data)\n")
    print("removed")
    for k in KINDS:
        print(f"  {k:<13}{gone[k]:>5} of {planted[k]:<5}{pct(gone[k], planted[k]):6.1f} %")
    print(f"  {'all':<13}{sum(gone.values()):>5} of {sum(planted.values()):<5}{result['removed']:6.1f} %")
    print("kept")
    for name, _ in patterns:
        print(f"  {name:<13}{kept[name]:>5} of {found[name]:<5}{pct(kept[name], found[name]):6.1f} %")
    print(f"  {'all':<13}{sum(kept.values()):>5} of {sum(found.values()):<5}{result['kept']:6.1f} %")
    print("untouched")
    print(f"  {'clean texts':<13}{untouched:>5} of {clean:<5}{result['untouched']:6.1f} %")
    if leaks:
        print(f"\nStill readable, first {min(show, len(leaks))} of {len(leaks)}:")
        for did, kind, value in leaks[:show]:
            print(f"  {did}  {kind:<8} {value}")
    if lost:
        print(f"\nCodes lost, first {min(show, len(lost))} of {len(lost)}:")
        for did, name, code in lost[:show]:
            print(f"  {did}  {name:<13} {code}")
    if changed:
        print(f"\nClean texts that changed, first {min(show, len(changed))} of {len(changed)}:")
        for did, before, after in changed[:show]:
            print(f"  {did}  before: {before}\n  {' ' * len(did)}  after:  {after}")
    return result

def check(rows):
    """Proves the scorer works: a step that does nothing, and a step that cheats with the answer key."""
    answers = {text: personal for _, text, personal in rows}
    def nothing(text):
        return text
    def cheat(text):
        for p in answers.get(text, []):
            text = text.replace(p["value"], f"[{p['type'].upper()}]")
        return text
    a = score(nothing, rows, quiet=True)
    b = score(cheat, rows, quiet=True)
    print(f"do nothing:  removed {a['removed']:5.1f} %  kept {a['kept']:5.1f} %  untouched {a['untouched']:5.1f} %")
    print(f"cheat:       removed {b['removed']:5.1f} %  kept {b['kept']:5.1f} %  untouched {b['untouched']:5.1f} %")
    assert (a["removed"], a["kept"], a["untouched"]) == (0.0, 100.0, 100.0), a
    assert (b["removed"], b["kept"], b["untouched"]) == (100.0, 100.0, 100.0), b
    print("scorer check passed")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Score the anonymisation step against the answer key.")
    parser.add_argument("--check", action="store_true", help="check the scorer with two fake steps")
    parser.add_argument("--show", type=int, default=5, help="how many examples of each problem to show")
    args = parser.parse_args()
    rows = load()
    if args.check:
        check(rows)
        sys.exit(0)
    sys.path.insert(0, SOLVIAI)
    try:
        from anonymise import anonymise
    except ModuleNotFoundError:
        sys.exit("No solviai/anonymise.py yet. Write a function anonymise(text) that returns the cleaned text.\n"
                 "To test the scorer itself, run with --check.")
    score(anonymise, rows, args.show)
