---
name: what-gets-rewarded
description: "Find out which features of a text go with getting more engagement on a platform, comparing each text only with the others on the same item: reviews of the same film, comments under the same video, replies to the same post, reviews of the same game or product. Takes a CSV (item, likes or platform position, text, optional extra measures) and writes a report: a table of features with strength, interval and effect size, a do / don't list of what the ranking rewards, a chart, and the limits. Use when someone asks what kind of review, comment or post gets liked, upvoted or shown first."
---

# What gets rewarded

Platforms reward some texts with likes, upvotes and the top of the page. This
skill measures what those texts have in common, and is honest about how
little that usually explains. It is a tool for studying a platform, not for
gaming one: the do / don't list describes what the ranking rewards, and the
report says why that is not advice.

**The key move: compare within an item.** A comment under a huge video gets
more likes than the best comment under a small one. So each text is placed
among the texts on its own item, from 0 (bottom) to 1 (top), and every feature
is compared only with the other texts on that item.

Paths below that start with `scripts/` or `examples/` are inside this skill's own
folder: use the full path to them, and write all output to the user's folder.

Say what each command does in one sentence before running it. Needs only
Python 3.8 or later. The texts stay on the user's machine: do not upload them,
and do not quote them at length in chat. The report contains numbers only.

## Step 1 · The data

Ask what platform and items the texts come from, how they were collected, and
what the engagement number is. Then check the CSV has one row per text with:

- an **item** column (which film, video, post … the text belongs to);
- **either** an engagement column (likes, upvotes; higher = more), **or** the
  platform's own order (position 1 = shown first);
- a **text** column, for the built-in features, and/or numeric columns with
  measures the user already has (for example a stance score from the `stance`
  plugin, or any measure built with the `text-measure` plugin).

Items with fewer than 5 texts are left out (`--min-group`). Ask how the texts
were chosen: if they are only the ones the platform shows first, say so in the
write-up, because the result then holds for those texts only.

## Step 2 · Run it

```sh
python3 scripts/rewarded.py TEXTS.csv --group-col item --engagement-col likes --text-col text --out results
python3 scripts/rewarded.py TEXTS.csv --group-col item --order-col position --text-col text --feature-cols stance --out results
```

Built-in features: length (log of word count), words per sentence, `!` and `?`
per 100 words, words in capitals (%), emoji per 100 words. They are counted,
not read, and work in most languages that use spaces between words.

It writes to the output folder:

- `report.md`: the data summary, a table of features, the do / don't list, the limits;
- `chart.svg`: each feature's r with its 90% interval (grey = no clear link);
- `features.csv`: each text's place and its features (numbers only, by id).

`examples/comments.csv` holds 80 made-up comments on 10 made-up items, to try it.

## Step 3 · Read it with the user

For each feature the report gives:

- **r**: how strongly the feature goes with a higher place, −1 to +1. Above 0 means more of it goes with ranking higher.
- **90% interval**: from resampling whole items. If it crosses 0, there is no clear link.
- **r²**: the share of the differences in place it lines up with. Usually small; say so.
- **places per SD**: how many places higher a text one standard deviation higher on the feature sits, in an item of typical size. This is the most concrete number for a reader.

The do / don't list holds only the features whose interval is clear of 0,
ranked by strength. Read the limits section with the user before they cite
anything. In particular: correlation is not cause; engagement also depends on
who wrote the text, when, and how the platform sorts; with several features
tested, about one in ten unrelated ones can look clear by chance.

## Step 4 · Writing it up

A short paragraph per clear feature, in plain words, with its places per SD
and r², plus the data summary and the limits. If no feature is clear, that is
the finding: on this data, the ranking does not reward any of these features
in a way that shows up.
