---
name: text-measure
description: "Build a rule-based measure of something in texts (stance, humour, criticism, casualness, hostility, any quality a researcher can define) and find out honestly how well it works. The person writes the definition in their own words first and hand-labels a sample; Claude writes the rules without seeing those labels; the rules are scored against the labels once, and the agreement is reported as it is, weak or strong. Use when someone wants to code, detect, score or count a quality across many reviews, comments, posts or other short texts."
---

# Build a text measure you can defend

A measure is only as good as the evidence that it agrees with a careful human
reader. This skill turns "can you detect X in these texts?" into five steps
that produce that evidence, and a short card that reports it.

The rules underneath everything:

- **The definition is the person's, in their own words, first.** Claude may ask
  questions about it and point out unclear edges. Claude does not write it.
- **Labels before rules.** The person labels a sample by hand before any rule exists.
- **Rules are written blind.** Claude writes the rules from the definition alone,
  without reading the label column.
- **Score once.** The first comparison against the labels is the result. Changing
  the rules after seeing the mismatches and scoring the same labels again only
  measures how well the rules memorised those labels. A revised version needs
  a fresh labelled sample.
- **Report what came out.** A weak result reported honestly is a finding. Never
  round a weak result up, and never invent or "fix" a label.
- **Texts stay where the person keeps them.** Do not upload texts to any
  outside service, and do not quote long passages back in chat. Refer to
  units by their id.

Paths below that start with `scripts/` or `examples/` are inside this skill's own
folder: use the full path to them, and write all output to the user's folder.

Say what each command does in one sentence before running it. The script
needs only Python 3.8 or later and its standard library.

## Step 1 · The definition

Ask what the person wants to measure, in which texts, and why. Then ask them
to write the definition, in a file (`measure/definition.md`) or in chat for you
to save word for word. A usable definition answers:

- **What counts** and **what does not**, with one made-up example of each.
- **The unit**: a sentence, or a whole text?
- **The scale**: yes / no, or levels (for example very negative … very positive).
- **The hard cases**: what happens with irony, quotations, questions, mixed feelings.

Read it back and ask about any edge a second reader would decide differently.
They revise it in their words. Save the final version with the date.

## Step 2 · The sample and the hand labels

Make a label sheet from the person's texts. The script reads a CSV (choose the
text column with `--text-col`) or a folder of `.txt` files:

```sh
python3 scripts/measure.py sheet TEXTS.csv --text-col text --unit sentence --n 60 --seed 1 --out measure/labels.csv
```

`--unit text` labels whole texts. The sheet has `id`, `text` and an empty
`label` column. 40–80 units is a sensible first sample. The person fills in
`label` by hand, using their definition, without help from Claude. If two people
can label, both should, in separate columns: that shows how hard the
definition is for humans before any rule is involved.

While they label, do not open the label column.

## Step 3 · The rules, written blind

From the definition alone, write the rules as readable lists in a JSON file
(`measure/rules.json`): words and short phrases, patterns for negation or
intensity, and anything the definition says to leave out. Then a small scorer
that applies them and writes one label per unit (`measure/rules_out.csv`, with
`id` and `rule`). Keep the rules plain enough that the person can read every
line and disagree with it. Write the date and the words "written before seeing
the labels" at the top of the rules file, and freeze it.

The `stance` plugin in this marketplace is a worked example of such a rule file
and scorer.

## Step 4 · Score once

```sh
python3 scripts/measure.py agree measure/labels.csv measure/rules_out.csv --human label --rule rule
```

It reports agreement (%), Cohen's kappa (agreement beyond chance), a
confusion table, and the ids where the two disagree. With levels such as
`vp p 0 n vn`, add `--collapse "vp:+,p:+,0:0,n:-,vn:-"` to also report agreement on
direction alone. Rough reading of kappa: below 0.2 slight, 0.2–0.4 fair,
0.4–0.6 moderate, 0.6–0.8 substantial, above 0.8 almost perfect. If two humans
labelled, run `agree` on their two columns too: the rules cannot be expected to
beat the humans' own agreement.

Look at the mismatches together, by id, and sort them into kinds (a word the
rules miss, irony, a quotation, a definition edge). Do not change the rules and
rescore the same sheet.

## Step 5 · The measure card

Write `measure/card.md`, one page:

- the definition (the person's words), and its date;
- the rules file, its date, and "written before seeing the labels";
- the sample: how many units, how they were drawn, who labelled;
- the result: agreement, kappa, the confusion table, the human–human agreement if there is one;
- the kinds of misses, described, not quoted;
- what the measure cannot see, and what it should not be used for;
- if the person decides to revise: what changed, and the fresh sample it was tested on.

Then the measure can be run on the full set of texts, and its numbers cited
with the card beside them.

## Files in this skill

- `scripts/measure.py`: `sheet` (make a label sheet) and `agree` (score once).
- `references/example-card.md`: a filled-in card for a made-up measure, to show the shape.
