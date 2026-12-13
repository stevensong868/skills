---
name: stance
description: "Score the stance of review texts: is the writer for or against what they review (a film, show, game, book, album, product)? Sentence by sentence (very positive, positive, neutral, negative, very negative) and per text (-1 to +1), with plain word rules the user can read and edit: negation flips, intensifiers count only next to a strong word, ambiguous feelings like 'cried' count for neither side. Use when someone wants stance, evaluative polarity or 'for / against' scores for many reviews or comments, without sending the texts to an outside service."
---

# Stance, with rules you can read

A small, transparent stance scorer. It will not beat a large language model on
accuracy. Its value is that every decision it makes can be read in one rules
file and argued with, and that it runs on the user's machine on any number of
texts.

**What counts as stance:** judgments of the work (*gripping, lazy, holds up,
falls flat*) and the writer's own clear feelings about it (*loved, bored,
blown away*). **What does not:** feelings that could go either way. *Cried,
scared, sad, devastated* are said both of works people love and works they
hate, so they are in no list on purpose. Plot description and context
(*watched it on a plane*) score 0.

Paths below that start with `scripts/` or `examples/` are inside this skill's own
folder: use the full path to them, and write all output to the user's folder.

Say what each command does in one sentence before running it. Needs only
Python 3.8 or later. Texts stay on the user's machine; do not upload them, and
refer to texts by id rather than quoting them at length.

## Run it

One text, printed sentence by sentence (quick check of the rules):

```sh
python3 scripts/stance.py "Not great, but the ending is really moving. Too long though."
```
```
 vp  Not great, but the ending is really moving.
 vn  Too long though.
text stance: -0.2  (positive weight 2, negative weight 3)
```

A CSV of texts (choose the column with `--text-col`, ids with `--id-col`):

```sh
python3 scripts/stance.py TEXTS.csv --text-col text --out stance.csv               # one row per text
python3 scripts/stance.py TEXTS.csv --text-col text --sentences --out sentences.csv  # one row per sentence
```

`stance.csv` has `id, stance, positive_weight, negative_weight, sentences`.
`stance` is blank when no stance word was found: report how many texts that is,
and do not treat blank as 0. `examples/reviews.csv` holds six made-up reviews to try.

## How a sentence is scored

1. Every positive or negative word or phrase is a hit, +1 or −1. Negative
   phrases are matched first, so *doesn't work* is not also counted as *works*.
2. A negation within the three words before a hit flips it: *not good* → −1.
   A strong word flips to a mild one: *not the worst* → +1.
3. A hit counts double ("very") if it is an extreme word (*masterpiece, unwatchable*),
   a *too …* phrase (*too long*), or has an intensifier right before it
   (*really boring*). Hedges (*a bit, rather*) never intensify.
4. The sum gives the direction; it is "very" if the winning side has a double hit.
5. A text's stance is (P − N) / (P + N) over all its weighted hits, from −1 to +1.

## Changing the rules

The lists are in `stance_rules.json`, as regular expressions of plain words.
To adapt them (another genre's vocabulary, another kind of review), copy the
file, edit the copy, and run with `--rules my_rules.json`. Keep the dated copy
you report. Before relying on the scores, check them against the user's own
hand labels with the `text-measure` plugin in this marketplace (label a sample
of sentences vp / p / 0 / n / vn, then
`measure.py agree … --collapse "vp:+,p:+,0:0,n:-,vn:-"`).

**How well it did when it was built:** on 52 hand-labelled sentences from film
reviews (one labeller, rules written before seeing the labels), it matched the
direction (+ / 0 / −) on 83% of sentences, Cohen's kappa 0.57 (moderate). Exact
levels match less often. Expect it to miss irony, quotations, and praise or
complaint phrased without any listed word. Some phrases (*walked out,
must-watch*) assume screen or stage works; review the lists for other media.
