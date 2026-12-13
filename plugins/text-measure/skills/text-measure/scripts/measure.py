#!/usr/bin/env python3
"""Label sheets and agreement for a hand-built text measure. Standard library only.

  sheet  make a random sample to label by hand
         python3 measure.py sheet TEXTS.csv --text-col text [--id-col id] [--unit sentence|text] [--n 60] [--seed 1] [--out labels.csv]
         python3 measure.py sheet FOLDER_OF_TXT_FILES --unit sentence --n 60

  agree  compare two label columns, once
         python3 measure.py agree LABELS.csv [OTHER.csv] --human label --rule rule [--key id] [--collapse "vp:+,p:+,0:0,n:-,vn:-"]
"""
import argparse, csv, pathlib, random, re, sys
from collections import Counter


def sentences(text):
    return [p.strip() for p in re.split(r"(?<=[.!?…])\s+|\n+", text.strip()) if p.strip()]


def read_texts(src, text_col, id_col):
    p = pathlib.Path(src)
    if p.is_dir():
        return [(f.stem, f.read_text(encoding="utf-8", errors="replace")) for f in sorted(p.glob("*.txt"))]
    with open(p, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        sys.exit("no rows in " + src)
    if text_col not in rows[0]:
        sys.exit(f"no column '{text_col}'; columns are: {', '.join(rows[0])}")
    return [((r.get(id_col) or str(i + 1)) if id_col else str(i + 1), r[text_col] or "") for i, r in enumerate(rows)]


def cmd_sheet(a):
    texts = [(i, t) for i, t in read_texts(a.src, a.text_col, a.id_col) if t.strip()]
    if a.unit == "sentence":
        units = [(f"{i}.{k + 1}", s) for i, t in texts for k, s in enumerate(sentences(t))]
    else:
        units = [(i, " ".join(t.split())) for i, t in texts]
    rnd = random.Random(a.seed)
    pick = sorted(rnd.sample(range(len(units)), min(a.n, len(units))))
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "text", "label", "note"])
        for j in pick:
            w.writerow([units[j][0], units[j][1], "", ""])
    print(f"wrote {len(pick)} {a.unit}s (of {len(units)}, seed {a.seed}) to {a.out}; fill in 'label' by hand")


def kappa(pairs):
    n = len(pairs)
    cats = sorted({x for p in pairs for x in p})
    po = sum(h == r for h, r in pairs) / n
    ch, cr = Counter(h for h, _ in pairs), Counter(r for _, r in pairs)
    pe = sum(ch[c] / n * cr[c] / n for c in cats)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan"), cats


def table(pairs, cats, hname, rname):
    w = max(6, max(len(c) for c in cats) + 2)
    m = Counter(pairs)
    print(f"\n  rows = {hname}, columns = {rname}")
    print(" " * w + "".join(c.rjust(w) for c in cats))
    for h in cats:
        print(h.rjust(w) + "".join(str(m[(h, r)]).rjust(w) for r in cats))


def cmd_agree(a):
    def load(path):
        with open(path, encoding="utf-8-sig", newline="") as fh:
            return list(csv.DictReader(fh))
    rows = load(a.labels)
    if a.other:
        other = {r[a.key]: r for r in load(a.other)}
        rows = [dict(r, **{a.rule: other[r[a.key]][a.rule]}) for r in rows if r[a.key] in other and a.rule in other[r[a.key]]]
    norm = lambda v: (v or "").strip().lower()
    got = [(r[a.key], norm(r.get(a.human)), norm(r.get(a.rule))) for r in rows]
    got = [g for g in got if g[1] and g[2]]
    if not got:
        sys.exit(f"no rows with both '{a.human}' and '{a.rule}' filled in")
    pairs = [(h, r) for _, h, r in got]
    po, k, cats = kappa(pairs)
    print(f"units compared: {len(pairs)}")
    print(f"agreement: {po:.0%}   Cohen's kappa: {k:.2f}")
    table(pairs, cats, a.human, a.rule)
    if a.collapse:
        mp = dict(x.split(":") for x in a.collapse.split(","))
        cp = [(mp.get(h, h), mp.get(r, r)) for h, r in pairs]
        po2, k2, cats2 = kappa(cp)
        print(f"\ncollapsed ({a.collapse}): agreement {po2:.0%}, kappa {k2:.2f}")
        table(cp, cats2, a.human, a.rule)
    miss = [(i, h, r) for i, h, r in got if h != r]
    print(f"\ndisagreements ({len(miss)}), id: {a.human} vs {a.rule}")
    for i, h, r in miss:
        print(f"  {i}: {h} vs {r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet")
    s.add_argument("src")
    s.add_argument("--text-col", default="text")
    s.add_argument("--id-col", default="id")
    s.add_argument("--unit", choices=["sentence", "text"], default="sentence")
    s.add_argument("--n", type=int, default=60)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--out", default="labels.csv")
    g = sub.add_parser("agree")
    g.add_argument("labels")
    g.add_argument("other", nargs="?")
    g.add_argument("--human", default="label")
    g.add_argument("--rule", default="rule")
    g.add_argument("--key", default="id")
    g.add_argument("--collapse")
    a = ap.parse_args()
    if a.cmd == "sheet" and a.id_col and not pathlib.Path(a.src).is_dir():
        with open(a.src, encoding="utf-8-sig", newline="") as fh:
            head = next(csv.reader(fh), [])
        if a.id_col not in head:
            a.id_col = None
    (cmd_sheet if a.cmd == "sheet" else cmd_agree)(a)


if __name__ == "__main__":
    main()
