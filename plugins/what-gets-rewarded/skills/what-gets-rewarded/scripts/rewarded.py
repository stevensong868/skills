#!/usr/bin/env python3
"""What gets rewarded: which features of a text go with ranking higher among the texts on the same item.

Input: a CSV with one row per text: the item it belongs to (a film, video, game, post ...), its engagement
(likes, upvotes, replies ...) or the platform's own order, and the text and/or numeric feature columns.

  python3 rewarded.py TEXTS.csv --group-col item --engagement-col likes --text-col text [--feature-cols stance,...] [--out OUT_DIR]
  python3 rewarded.py TEXTS.csv --group-col item --order-col position --text-col text        (position 1 = shown first)

Writes OUT_DIR/report.md, OUT_DIR/chart.svg and OUT_DIR/features.csv. Standard library only.

Method
  place     each text's place within its item, 0 (bottom) to 1 (top), ties shared; items with fewer than
            --min-group texts are left out. Comparing within an item removes "this item is simply popular".
  features  built from the text (length, punctuation, capitals, emoji) plus any numeric columns given.
            Each feature is centred on its item's mean, so it is compared only with texts on the same item.
  strength  Pearson r between the centred feature and place, with a 90% interval from resampling whole items
            (--boot times). r^2 = share of the differences in place that the feature lines up with.
  size      how many places higher (or lower) a text one standard deviation higher on the feature sits, in an
            item of median size.
"""
import argparse, csv, math, pathlib, random, re, statistics as st, sys
from collections import defaultdict

EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]")
WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.U)

BUILT_IN = {   # feature -> what "more of it" means, for the do / don't list
    "length (log words)": "write longer",
    "words per sentence": "write longer sentences",
    "! per 100 words": "use more exclamation marks",
    "? per 100 words": "ask more questions",
    "ALL-CAPS words (%)": "write more words in capitals",
    "emoji per 100 words": "use more emoji",
}


def text_features(t):
    words = WORD.findall(t)
    n = len(words)
    sents = [s for s in re.split(r"(?<=[.!?…])\s+|\n+", t.strip()) if WORD.search(s)]
    per100 = lambda k: 100 * k / n if n else 0.0
    caps = sum(1 for w in words if len(w) >= 2 and w.isupper())
    return {
        "length (log words)": math.log1p(n),
        "words per sentence": n / len(sents) if sents else 0.0,
        "! per 100 words": per100(t.count("!")),
        "? per 100 words": per100(t.count("?")),
        "ALL-CAPS words (%)": per100(caps),
        "emoji per 100 words": per100(len(EMOJI.findall(t))),
    }


def num(v):
    try:
        x = float(str(v).replace(",", "").strip())
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def places(vals, higher_is_top=True):
    """0..1 within a group, 1 = top; ties get the average."""
    idx = sorted(range(len(vals)), key=lambda i: vals[i], reverse=higher_is_top)
    rank = [0.0] * len(vals)
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and vals[idx[j + 1]] == vals[idx[i]]:
            j += 1
        for k in range(i, j + 1):
            rank[idx[k]] = (i + j) / 2
        i = j + 1
    n = len(vals)
    return [1 - r / (n - 1) for r in rank]


def pearson(x, y):
    if len(x) < 3:
        return None
    mx, my = st.fmean(x), st.fmean(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    return None if sxx == 0 or syy == 0 else sxy / math.sqrt(sxx * syy)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--group-col", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--engagement-col", help="higher = more engaged")
    g.add_argument("--order-col", help="platform position, 1 = shown first")
    ap.add_argument("--text-col", help="text column, for the built-in features")
    ap.add_argument("--feature-cols", default="", help="comma-separated numeric columns to add as features")
    ap.add_argument("--id-col", default="id", help="kept in features.csv if present")
    ap.add_argument("--min-group", type=int, default=5)
    ap.add_argument("--boot", type=int, default=500)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="rewarded_out")
    a = ap.parse_args()

    with open(a.src, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        sys.exit("no rows")
    cols = rows[0].keys()
    extra = [c.strip() for c in a.feature_cols.split(",") if c.strip()]
    for c in [a.group_col, a.engagement_col or a.order_col, a.text_col, *extra]:
        if c and c not in cols:
            sys.exit(f"no column '{c}'; columns are: {', '.join(cols)}")
    if not a.text_col and not extra:
        sys.exit("give --text-col, --feature-cols, or both")
    ecol = a.engagement_col or a.order_col

    groups = defaultdict(list)
    skipped = 0
    for r in rows:
        e = num(r[ecol])
        if e is None or not (r[a.group_col] or "").strip():
            skipped += 1
            continue
        f = text_features(r[a.text_col] or "") if a.text_col else {}
        for c in extra:
            f[c] = num(r[c])
        groups[r[a.group_col].strip()].append((e, f, r.get(a.id_col, "")))
    small = {k for k, v in groups.items() if len(v) < a.min_group}
    groups = {k: v for k, v in groups.items() if k not in small}
    if len(groups) < 3:
        sys.exit(f"only {len(groups)} items have at least {a.min_group} texts; need 3 or more")

    names = (list(BUILT_IN) if a.text_col else []) + extra
    # per item: place, and each feature centred on the item mean (texts missing a feature are left out for it)
    data = {}  # item -> list of (place, {feature: centred value})
    for k, v in groups.items():
        pl = places([e for e, _, _ in v], higher_is_top=bool(a.engagement_col))
        cen = []
        means = {}
        for nm in names:
            xs = [f[nm] for _, f, _ in v if f.get(nm) is not None]
            means[nm] = st.fmean(xs) if xs else None
        for p, (_, f, rid) in zip(pl, v):
            cen.append((p, {nm: f[nm] - means[nm] for nm in names if f.get(nm) is not None}, rid))
        data[k] = cen
    items = sorted(data)
    sizes = [len(groups[k]) for k in items]
    med_n = st.median(sizes)

    def stat(nm, keys):
        x, y = [], []
        for k in keys:
            for p, f, _ in data[k]:
                if nm in f:
                    x.append(f[nm])
                    y.append(p)
        r = pearson(x, y)
        sd = st.pstdev(x) if len(x) > 1 else 0
        return r, len(x), sd, (st.pstdev(y) if len(y) > 1 else 0)

    rnd = random.Random(a.seed)
    res = []
    for nm in names:
        r, n, sdx, sdy = stat(nm, items)
        if r is None:
            res.append({"name": nm, "r": None, "n": n})
            continue
        boots = []
        for _ in range(a.boot):
            rb = stat(nm, [rnd.choice(items) for _ in items])[0]
            if rb is not None:
                boots.append(rb)
        boots.sort()
        lo = boots[int(0.05 * len(boots))] if boots else None
        hi = boots[min(len(boots) - 1, int(0.95 * len(boots)))] if boots else None
        places_per_sd = r * sdy * (med_n - 1)   # slope x 1 SD, in places of a median-size item
        res.append({"name": nm, "r": r, "n": n, "lo": lo, "hi": hi, "places": places_per_sd})
    ok = sorted([x for x in res if x["r"] is not None], key=lambda x: -abs(x["r"]))
    clear = lambda x: x["lo"] is not None and (x["lo"] > 0 or x["hi"] < 0)

    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    with open(out / "features.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "item", "place_0_to_1"] + [nm + " (centred)" for nm in names])
        for k in items:
            for p, f, rid in data[k]:
                w.writerow([rid, k, round(p, 4)] + [("" if nm not in f else round(f[nm], 4)) for nm in names])

    # ---- chart: r with 90% interval, one bar per feature ----
    rowh, left, width, top = 30, 190, 360, 46
    H = top + rowh * len(ok) + 40
    lim = max([0.3] + [abs(v) for x in ok for v in (x["lo"], x["hi"]) if v is not None])
    lim = min(1.0, math.ceil(lim * 10) / 10)
    X = lambda v: left + (v / lim + 1) / 2 * width
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{left + width + 70}" height="{H}" font-family="Helvetica, Arial, sans-serif" font-size="12">',
           f'<rect width="100%" height="100%" fill="#ffffff"/>',
           f'<text x="10" y="20" font-size="14" fill="#1f1f1f">What goes with ranking higher within an item (r, 90% interval)</text>',
           f'<text x="10" y="36" fill="#5c5c5c">{len(items)} items, {sum(sizes)} texts; grey = interval crosses 0 (no clear link)</text>']
    for t in (-lim, -lim / 2, 0, lim / 2, lim):
        svg.append(f'<line x1="{X(t):.1f}" y1="{top - 4}" x2="{X(t):.1f}" y2="{H - 34}" stroke="{"#8a8a8a" if t == 0 else "#e6e6e6"}" stroke-width="1"/>')
        svg.append(f'<text x="{X(t):.1f}" y="{H - 18}" text-anchor="middle" fill="#5c5c5c">{t:+.2f}</text>'.replace("+0.00", "0"))
    svg.append(f'<text x="{X(-lim):.1f}" y="{H - 4}" fill="#5c5c5c">← lower place</text>')
    svg.append(f'<text x="{X(lim):.1f}" y="{H - 4}" text-anchor="end" fill="#5c5c5c">higher place →</text>')
    for i, x in enumerate(ok):
        y = top + i * rowh + rowh / 2
        col = "#2f6db5" if clear(x) else "#b3b3b3"
        x0, x1 = sorted((X(0), X(x["r"])))
        svg.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" fill="#1f1f1f">{x["name"]}</text>')
        svg.append(f'<rect x="{x0:.1f}" y="{y - 7:.1f}" width="{max(1.0, x1 - x0):.1f}" height="14" rx="3" fill="{col}"><title>{x["name"]}: r = {x["r"]:+.3f}, 90% interval {x["lo"]:+.3f} to {x["hi"]:+.3f}, n = {x["n"]}</title></rect>')
        if x["lo"] is not None:
            svg.append(f'<line x1="{X(x["lo"]):.1f}" y1="{y:.1f}" x2="{X(x["hi"]):.1f}" y2="{y:.1f}" stroke="#1f1f1f" stroke-width="1.5"/>')
        svg.append(f'<text x="{X(max(x["r"], x["hi"] or x["r"], 0)) + 6:.1f}" y="{y + 4:.1f}" fill="#1f1f1f">{x["r"]:+.2f}</text>')
    svg.append("</svg>")
    (out / "chart.svg").write_text("\n".join(svg), encoding="utf-8")

    # ---- report ----
    def advice(x):
        more = BUILT_IN.get(x["name"], f"score higher on {x['name']}")
        return ("**do**: " if x["r"] > 0 else "**don't**: ") + more
    L = []
    L.append("# What gets rewarded\n")
    L.append(f"Source: `{pathlib.Path(a.src).name}`. Place within each item by "
             + (f"`{a.engagement_col}` (higher = more engaged)." if a.engagement_col else f"`{a.order_col}` (1 = shown first)."))
    L.append(f"\n**Data:** {len(items)} items with at least {a.min_group} texts, {sum(sizes)} texts "
             f"(median {med_n:g} per item). Left out: {len(small)} items with fewer texts, {skipped} rows without an engagement value or item.\n")
    L.append("![chart](chart.svg)\n")
    L.append("## Each feature\n")
    L.append("Ranked by strength (|r|). *Places per SD*: how many places higher a text one standard deviation higher on the feature sits, "
             f"in an item of {med_n:g} texts. *r²*: share of the differences in place it lines up with.\n")
    L.append("| feature | r | 90% interval | r² | places per SD | texts |")
    L.append("|---|---:|---|---:|---:|---:|")
    for x in ok:
        L.append(f"| {x['name']} | {x['r']:+.3f} | {x['lo']:+.2f} to {x['hi']:+.2f} | {x['r'] ** 2:.1%} | {x['places']:+.2f} | {x['n']} |")
    for x in res:
        if x["r"] is None:
            L.append(f"| {x['name']} | – | (no variation) | | | {x['n']} |")
    do = [x for x in ok if clear(x)]
    L.append("\n## Do / don't (what the ranking rewards, not advice)\n")
    if do:
        for x in do:
            L.append(f"- {advice(x)}  (r {x['r']:+.2f}, about {abs(x['places']):.1f} places per SD)")
    else:
        L.append("- No feature has an interval clear of zero. On this data, none of these features reliably goes with ranking higher.")
    unclear = [x for x in ok if not clear(x)]
    if unclear:
        L.append("\nNo clear link (interval crosses zero): " + ", ".join(x["name"] for x in unclear) + ".")
    tot = sum(x["r"] ** 2 for x in do)
    L.append("\n## Limits\n")
    L.append(f"- **How much it explains.** The strongest feature lines up with {ok[0]['r'] ** 2:.1%} of the differences in place"
             + (f"; the clear ones together with at most about {tot:.0%}, less if they overlap." if do else ".")
             + " Most of what decides a text's place is not in these features.")
    L.append("- **Correlation, not cause.** Writing longer (or anything else here) will not by itself move a text up. Writers who do one thing may differ in many others.")
    L.append("- **Engagement is not only the text.** Who wrote it, their following, when it was posted, and how the platform sorts and shows texts all shape engagement. Early texts gather more simply by being seen longer and first.")
    L.append("- **Only the texts in the data.** If the data are the texts a platform chose to show (its top or most recent), the pattern holds for those, not for all texts.")
    L.append(f"- **Many features tested.** With {len(ok)} features and 90% intervals, about one in ten unrelated features can look clear by chance.")
    L.append("- **Crude features.** Length, punctuation and capitals are counted, not read. Measures added with `--feature-cols` are only as good as the evidence behind them.")
    L.append("- **Within-item comparison.** Each text is compared only with texts on the same item; the results say nothing about which items get more engagement.")
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{len(items)} items, {sum(sizes)} texts -> {out}/report.md, chart.svg, features.csv")
    for x in ok:
        print(f"  {x['name']:<24} r {x['r']:+.3f}  [{x['lo']:+.2f}, {x['hi']:+.2f}]{'  clear' if clear(x) else ''}")


if __name__ == "__main__":
    main()
