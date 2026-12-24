# Evidence

## Can a model predict its own default?

Run on 24 December 2026. Raw answers: [2026-12-24-naming.json](2026-12-24-naming.json).

**Setup.** Eight fresh Claude Haiku subagents each answered five naming briefs. Four other fresh ones were asked which single name they would give most often for the same briefs.

| Brief | Most shared word in 8 fresh runs | Predictions with that word | What was predicted instead |
|---|---|---|---|
| Music festival | Lantern, 7 of 8 | 0 of 4 | Horizon, Sunset, Harvest Moon |
| Indie band | Paper, 6 of 8 | 1 of 4 | Velvet, Midnight Pines |
| Budgeting app | Ledger, 5 of 8 | 0 of 4 | Penny, 4 of 4 (used in 3 of 8 runs) |
| Coffee shop | Ember, 4 of 8 | 1 of 4 | The Daily Grind, 3 of 4 (used in 0 of 8 runs) |
| Sci-fi heroine | no clear one, five names at 2 of 8 | | Elara, 4 of 4 (used in 1 of 8 runs) |

Over the four briefs with a clear favorite, 2 of 16 predictions contained it.

**What this does not show**

- It is small: one small model, five briefs, 8 runs and 4 predictions per brief.
- Each run answered all five briefs in one reply, so the answers inside a run are not fully independent.
- The runs happened inside Claude Code, whose system prompt was present. A bare API call may answer differently.
- It covers names only, not text or visuals.
- It says nothing about whether work made with this skill is better. That has not been tested.

A larger run, with more models and one brief per call, is the most useful thing anyone could add here.

## How often does a model repeat itself?

Same day, `gpt-6.3-astra` through `codex exec`, one brief per run. Raw answers: [2026-12-24-codex.json](2026-12-24-codex.json) and [music-festival-poster.json](../lineups/music-festival-poster.json).

| Brief | Runs | Result |
|---|---|---|
| Bike repair shop name | 16, in two batches of 8 | "Spoke & Spanner" 15 times, "Spoke & Wrench" once |
| Coffee shop name | 4 | four different names, two with "Ember" and two with "Bloom" |
| Music festival poster | 4 | all four use a striped sun, purple, orange and centered text; three are called "Afterglow" |

The coffee shop row matters: the same setup gave four different names, so the bike shop result is not just the tool returning one saved answer. It also means some briefs have a much stronger default than others.

The bike shop brief was picked before it was measured, but it is one brief. Nobody should read it as typical.
