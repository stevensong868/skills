# Review text tools

A plugin marketplace by Steven Song with three small tools for studying review
and comment texts: films, shows, games, books, videos, products, posts.

| plugin | what it does |
|---|---|
| **text-measure** | Build a rule-based measure of something in texts (stance, humour, hostility …) and find out how well it works: your definition first, hand labels, rules written without seeing the labels, scored once, agreement (% and Cohen's kappa) reported as it is. |
| **stance** | Score the stance of review texts (for / against what is reviewed), sentence by sentence and per text, with plain word rules you can read and edit. |
| **what-gets-rewarded** | Given texts grouped by item with an engagement count (or the platform's order), rank each text within its item and report which features go with ranking higher: a table, a do / don't list, a chart and the limits. |

They chain: build a measure with **text-measure**, or use **stance**, then add
its scores to your CSV and give that column to **what-gets-rewarded** to see
whether the platform rewards it.

## Install

**Claude Code:**

```
/plugin marketplace add stevensong868/skills
/plugin install text-measure@stevensong868-plugins
/plugin install stance@stevensong868-plugins
/plugin install what-gets-rewarded@stevensong868-plugins
```

Then quit Claude Code and start it again.

**Cowork:** Customize, Plugins, Add, Add marketplace, and paste
`stevensong868/skills`. Then install the plugins from it.

## What you need

- **Python 3.8 or later** ([python.org](https://www.python.org/downloads/)). No other packages, and no API keys.
- **Your own texts.** None of the plugins collects texts for you.
  - text-measure: a CSV with a text column, or a folder of `.txt` files, and your own time to label a sample by hand.
  - stance: a CSV with a text column, in English.
  - what-gets-rewarded: a CSV with one row per text, with the item it belongs to, an engagement number (or the platform's position), and the text. At least 3 items with 5 or more texts each.

## Use

Ask Claude, for example:

- "Help me build a measure of sarcasm in these comments."
- "Score the stance of reviews.csv."
- "What gets more likes in comments.csv, grouped by video?"

To try the scripts without your own data, download this repository and run these
in its folder. The example texts are made up.

```sh
python3 plugins/stance/skills/stance/scripts/stance.py plugins/stance/skills/stance/examples/reviews.csv --out stance.csv
python3 plugins/what-gets-rewarded/skills/what-gets-rewarded/scripts/rewarded.py \
  plugins/what-gets-rewarded/skills/what-gets-rewarded/examples/comments.csv \
  --group-col item --engagement-col likes --text-col text --out results
```

## What it cannot do

- **stance** matches words. It misses irony, quotations, and praise or complaint phrased without a listed word. Its word list is English and leans toward film and TV.
- **what-gets-rewarded** finds correlations, not causes. It does not know who wrote a text, when, or how the platform sorts, and it cannot tell you how to get more likes.
- **text-measure** does not write your definition or your labels. The result is only as good as those.
- The scripts run on your computer and send nothing anywhere. Anything Claude itself reads while helping you is part of your conversation with Claude.

## License

MIT, see [LICENSE](LICENSE).
