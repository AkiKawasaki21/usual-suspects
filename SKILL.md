---
name: usual-suspects
description: 'Measures what AI models say by default for a creative brief, then helps you make something else and checks it. Use when a creative choice is left open: names, taglines, slogans, titles, short copy, characters, posters, logos, page or app looks. Also use when the user says "too generic", "sounds like AI", "looks like AI", "everyone has this", "seen it before", or asks how original something is. Not for code identifiers, bug fixes, factual writing, or choices the user already made.'
---

# usual-suspects

You cannot tell what your own default is by thinking about it. In this repo's first test, a model asked to predict its most common music festival name never predicted "Lantern", which it then used in 7 of 8 fresh runs. So do not guess the average answer. Look it up or measure it, then make something else.

Paths below are relative to this skill's folder. If `python3` is missing, use `python` or `py`.

## 1. Get the lineup

A lineup is a set of answers from fresh runs of a model that saw only the brief.

1. Look for one: `python3 scripts/suspects.py find "<brief>"`. It is free. Exit code 3 means there is none. If one comes back, make sure its brief really is the same kind of thing.
2. If there is none, measure one: `python3 scripts/suspects.py sample "<brief>" --id <short-id> --kind name|text|visual`. It runs the `claude` or `codex` command 8 times and saves the result for next time. Add `--model` to pick a small, cheap model.
3. If no command is available or signed in, say so in one line and carry on with a stated guess: "I could not measure this, so the default here is my guess." Never present a guess as a measurement, and never invent counts.

Write the brief the way a stranger would type it: the kind of thing and nothing more. "Name a new coffee shop", not the user's business plan. That is what shows the default, and it keeps private details out of the runs.

Sampling uses the user's own plan or credits. Eight short answers need no permission. Before a visual lineup, or more than 8 runs, say how many runs you want and wait for a yes. Do not use subagents as samplers: each one loads a whole agent setup to produce one line.

## 2. Read it as a map

The script counts shared words, shapes and visual marks. It cannot see ideas, so read the raw answers yourself and finish this sentence: "They all ___." For coffee shops: they all pair two warm, old-fashioned nouns. That shared idea is the thing to leave, not only the listed words. Swapping "Ember & Oak" for "Cinder & Ash" passes the script and is still the same answer.

## 3. Build from the case

Write down three facts that are true here and would be false for a competitor: the street, the owner's old job, the thing customers complain about, the odd rule, the constraint. Use what the conversation and the project already give you. Make the answer out of one of those facts.

If you have no such facts:

- For something short, make it from an assumption you name, then ask for the one fact that would improve it most.
- For something long or costly, ask for that fact first.

Different is not the target. Fitting is. The lineup only tells you where the crowd stands. If you cannot say in one sentence which fact an answer came from, drop it, however odd it is.

When you offer several options, build each from a different fact, and say which one you would pick.

## 4. Check it

`python3 scripts/suspects.py check <id> "<answer>"`, or `--file <path>` for SVG, HTML and long text. Exit code 0 is clear, 1 is suspect, 4 means there was nothing to compare, which is not the same as clear.

- Suspect: go back to step 3 and use another fact. Do not reach for a synonym.
- Still suspect after three tries: show your best one and say what it shares with the lineup.
- Clear means the answer does not repeat this lineup. It does not mean the answer is good, or that no person has used it. For a business or product name, tell the user to check trademarks and domains.

## 5. Show the receipt

Give the answer first. Then add one line with the count and the fact, for example: "Fresh runs said Lantern 7 of 8 times; this one comes from your venue being a closed tram depot." Leave the line out when the user wants only the piece itself, and never put it inside the piece.

## Visual work

- A visual lineup compares colors, fonts, gradients, centering and corners. Four runs are enough to see the usual look.
- Decide the look from the same three facts: what the thing is made of, where people meet it, what they need from it first.
- Moving off the usual look never costs function. Text stays readable, buttons look pressable, the key information is found first. Render the result and look at it before you show it.
- Do not land on one escape every time. If your last piece answered "looks like AI" with paper grain, a cream ground or a hand-drawn wobble, that is your new usual suspect.

## The user decides

- Standing rules, brand guides and style files win over this skill. Use it only on what they leave open.
- If the user likes a suspect, keep it. Tell them once that it is common, then help them make it work.
- If they ask for the plain or standard version, give them that.
- Keep the length, format and language they asked for.
