# Contributing

## Add a lineup

1. Measure it, with one brief per lineup and at least 8 runs:

   ```
   python3 scripts/suspects.py sample "Write a tagline for a gym." --kind text --id gym-tagline --model <model>
   ```

2. Read the raw answers. Keep all of them, including the dull ones and the odd ones. A lineup with answers removed is not a measurement.
3. Copy the file from `~/.local/state/usual-suspects/lineups/` into `lineups/`. The file name must match the `id`.
4. Run `python3 scripts/suspects.py validate`.
5. Open a pull request that names the model and the exact command you ran.

Keep the brief generic, as a stranger would type it. Leave out private names, clients and unreleased products, because the file is public.

To collect answers another way, pipe them in one per line with `suspects.py add "<brief>" --id <id> --model <model>`, and say in the pull request how you got them.

## Change the skill text

`SKILL.md` is what the agent reads, so a change of wording is a change of behavior. Run the same brief several times with the old text and the new, and show both sets in the pull request.

## Change the scripts

Standard library only, Python 3.9 or newer. Write a failing test first, then run:

```
python3 -m unittest
```
