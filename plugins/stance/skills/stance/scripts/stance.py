#!/usr/bin/env python3
"""Stance of review texts, with readable word rules (../stance_rules.json). Standard library only.

Each sentence gets vp / p / 0 / n / vn (very positive ... very negative):
  - every positive or negative word or phrase found is one hit, +1 or -1;
  - a negation within the three words before it flips it ("not good" -> -1, "not the worst" -> +1);
  - a hit is "very" (weight 2) if it is an extreme word, a "too ..." phrase, or has an intensifier right before it;
  - the sentence's sum decides the direction; it is "very" if the winning side has a very hit; a tie is 0.
A text's stance runs from -1 to +1: (P - N) / (P + N) over its weighted hits; no hits = blank (no stance).

  python3 stance.py "Not great, but the ending is really moving."      one text, printed sentence by sentence
  python3 stance.py TEXTS.csv --text-col text [--id-col id] [--out stance.csv]            one row per text
  python3 stance.py TEXTS.csv --text-col text --sentences [--out stance_sentences.csv]    one row per sentence
  python3 stance.py --rules my_rules.json ...                                             use an edited copy of the rules
"""
import argparse, csv, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent


def load_rules(path):
    R = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    c = lambda k: re.compile(R[k], re.I)
    return {k: c(k) for k in ("positive", "negative", "too", "extreme", "intensifier", "negation")}


def sentences(text):
    return [p.strip() for p in re.split(r"(?<=[.!?…])\s+|\n+", text.strip()) if p.strip()]


def hits(s, R):
    out, taken = [], []
    for m in R["too"].finditer(s):
        out.append(-2)
        taken.append(m.span())
    for pat, sign in ((R["negative"], -1), (R["positive"], 1)):   # negative first: "doesn't work" before "works"
        for m in pat.finditer(s):
            a, b = m.span()
            if any(x < b and a < y for x, y in taken):
                continue
            taken.append((a, b))
            before = s[:a]
            v = sign * (2 if R["extreme"].fullmatch(m.group(0)) or R["intensifier"].search(before) else 1)
            if R["negation"].search(before):
                v = -v if abs(v) == 1 else -v // 2
            out.append(v)
    return out


def label(s, R):
    h = hits(s, R)
    t = sum(h)
    if t == 0:
        return "0"
    side = [x for x in h if (x > 0) == (t > 0)]
    return ("v" if any(abs(x) == 2 for x in side) else "") + ("p" if t > 0 else "n")


def score(text, R):
    h = [x for s in sentences(text) for x in hits(s, R)]
    P, N = sum(x for x in h if x > 0), -sum(x for x in h if x < 0)
    return (None if P + N == 0 else round((P - N) / (P + N), 3)), P, N


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="a CSV file, or a text in quotes")
    ap.add_argument("--text-col", default="text")
    ap.add_argument("--id-col", default="id")
    ap.add_argument("--sentences", action="store_true", help="one row per sentence")
    ap.add_argument("--out")
    ap.add_argument("--rules", default=str(HERE.parent / "stance_rules.json"))
    a = ap.parse_args()
    R = load_rules(a.rules)

    if not (a.src.lower().endswith(".csv") and pathlib.Path(a.src).is_file()):
        for s in sentences(a.src):
            print(f"{label(s, R):>3}  {s}")
        sc, P, N = score(a.src, R)
        print(f"text stance: {'none' if sc is None else sc}  (positive weight {P}, negative weight {N})")
        return

    with open(a.src, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        sys.exit("no rows")
    if a.text_col not in rows[0]:
        sys.exit(f"no column '{a.text_col}'; columns are: {', '.join(rows[0])}")
    idc = a.id_col if a.id_col in rows[0] else None
    out = a.out or ("stance_sentences.csv" if a.sentences else "stance.csv")
    n_stance = 0
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if a.sentences:
            w.writerow(["id", "sentence_no", "stance", "sentence"])
        else:
            w.writerow(["id", "stance", "positive_weight", "negative_weight", "sentences"])
        for i, r in enumerate(rows):
            rid, text = (r[idc] if idc else str(i + 1)), (r[a.text_col] or "")
            if a.sentences:
                for k, s in enumerate(sentences(text)):
                    w.writerow([rid, k + 1, label(s, R), s])
            else:
                sc, P, N = score(text, R)
                n_stance += sc is not None
                w.writerow([rid, "" if sc is None else sc, P, N, len(sentences(text))])
    if a.sentences:
        print(f"wrote sentence labels for {len(rows)} texts to {out}")
    else:
        print(f"scored {len(rows)} texts ({n_stance} with a stance) to {out}")


if __name__ == "__main__":
    main()
