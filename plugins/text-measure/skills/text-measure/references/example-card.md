# Measure card (example, made up): "Spoiler warning"

Everything below is invented to show the shape of a card.

**Definition** (the researcher's words, 3 March): a sentence counts as a spoiler
warning if it tells the reader that what follows, or the text as a whole, gives
away plot. It does not count if it only says the text contains no spoilers.
Unit: sentence. Scale: yes / no. Hard cases: jokes ("spoiler: it's good") count
as no; a warning in another language counts as yes.

**Rules** (`rules.json`, 4 March, written before seeing the labels): the words
*spoiler(s), spoils, plot details ahead, don't read if*; excluded when
preceded within three words by *no, without, free of*.

**Sample:** 60 sentences, random (seed 1) from 400 comments. Labelled by the
researcher; 30 of them also by a second reader.

**Result (scored once):** agreement 93%, Cohen's kappa 0.71 (substantial).
Human–human on the 30 double-labelled: 97%, kappa 0.85.

|            | rule: no | rule: yes |
|------------|---------:|----------:|
| human: no  | 49       | 3         |
| human: yes | 1        | 7         |

**Kinds of misses:** joke uses of "spoiler" (3, counted as yes by the rules);
one warning written only as an emoji (missed).

**What it cannot see:** spoilers given without a warning; warnings in languages
the word list does not cover. Do not use it to estimate how often texts contain
spoilers, only how often writers warn about them.
