# usual-suspects

![A police lineup. Spoke stands tallest at 8 of 8 runs, then Lantern at 7, Paper at 6 and Ember at 4. A dashed red outline marks an empty spot for Daily Grind, which the model predicted and never used.](images/lineup.png)

Ask GPT-6.3 Astra to name a bike repair shop in 16 fresh chats and it says "Spoke & Spanner" in 15 of them.

Models have favorites like this, and they are bad at knowing what they are. Claude Haiku put "Lantern" in 7 of 8 music festival names, but when asked to predict its most common answer it never mentioned Lantern. So a prompt that says "avoid the obvious" asks the model to dodge something it can't see.

This agent skill measures it instead. It asks fresh copies of a model your brief, counts what they share, helps your agent build something from the facts of your project, and checks the result against the count.

```
$ python3 scripts/suspects.py check music-festival-name "Lantern Bay"
SUSPECT: Lantern Bay
  lantern: 7 of 8 runs  (also lanternfall)

$ python3 scripts/suspects.py check music-festival-name "Third Rail Weekend"
CLEAR: Third Rail Weekend
```

It works on looks too. These are four fresh runs of "Design a poster for a music festival as a 400x600 SVG", none left out:

![Four nearly identical posters: a striped orange sun over purple waves, small birds, pink and cream lettering. Three are called Afterglow.](images/four-posters.png)

Try it in the browser: [name something and see if a model got there first](https://aleksav.tech/papers/usual-suspects).

These are small tests. The [evidence page](evidence/README.md) has every raw answer and says what they don't show.

## Install

With the [skills](https://github.com/vercel-labs/skills) CLI, for Claude Code, Codex, Cursor and others:

```
npx skills add AkiKawasaki21/usual-suspects
```

As a Claude Code plugin:

```
/plugin marketplace add AkiKawasaki21/usual-suspects
/plugin install usual-suspects@usual-suspects
```

Or clone it into your agent's skills folder. It needs Python 3.9 or newer and no packages.

## Use

Ask for creative work the way you normally would, or name the skill:

> Name my bike repair shop. It's in an old bank and we keep the wheels in the vault. Use usual-suspects.

You can also run it yourself.

| Command | What it does |
|---|---|
| `suspects.py find "name for my coffee shop"` | Finds a saved lineup that fits your brief |
| `suspects.py sample "Name a new bakery." --id bakery` | Asks a model 8 times and saves what it says |
| `suspects.py show bakery` | Shows the count and every raw answer |
| `suspects.py check bakery "Flour & Stone"` | Exits 0 if clear, 1 if suspect, 4 if there is nothing to compare |
| `suspects.py check poster --file poster.svg` | The same for an SVG or HTML page |
| `suspects.py list` | Lists every lineup |

`sample` uses the `claude` or `codex` command you already have, so it spends your own plan or credits. Each run starts in an empty folder and skips your settings. If you keep a global `AGENTS.md` for Codex, it may still be read. For any other model, pass your own command:

```
python3 scripts/suspects.py sample "Name a new bakery." --id bakery --cmd 'ollama run llama3 {prompt}'
```

Your lineups are saved in `~/.local/state/usual-suspects/`, outside the skill, so updates leave them alone.

## Add a lineup

Every lineup added here saves everyone else a measurement. There are seven so far, six for names and one for posters, from two models. Taglines, landing pages, logos and every other model are wide open. [CONTRIBUTING.md](CONTRIBUTING.md) has the steps.

## Limits

- It measures what a model says, not what people have already used. "The Daily Grind" passes the coffee shop check because the model never said it, though plenty of real cafés have. Search before you commit to a name.
- The script counts words, sentence shapes and visual marks. It can't tell that "Cinder & Ash" is the same idea as "Ember & Oak". The skill asks the agent to judge that part.
- Eight runs show strong habits and miss weak ones. A word at 2 of 8 may be chance.
- Whether the finished work is better has not been tested. Clear only means it doesn't repeat the lineup.
- It compares whole words, so it is weaker for languages written without spaces, such as Chinese, Japanese and Thai.
- Visual checks read SVG and HTML with inline styles. They can't see linked stylesheets or images.
- It has only been used on macOS so far. The tests are set up to run on Linux and Windows too.
- Models change. Each lineup carries its model and date.

## Credit

The idea of steering a model off its first pick comes from [antialgorithm](https://github.com/mankidev/antialgorithm) by mankidev, which is well worth using. It has the model name its own default and rolls a random seed to get away from it. This project measures the default and starts from your project's facts. The code and text here were written from scratch.

## License

[MIT](LICENSE). Made by [Aleksa Vujosevic](https://aleksav.tech).
