#!/usr/bin/env python3
"""usual-suspects: measure what a model says by default, then check your answer against it."""
import argparse
import os
import sys
import time

import patterns
import sampler
import store
import visual

CLEAR, MATCH, FAILED, NOT_FOUND, NOTHING = 0, 1, 2, 3, 4
BAR = 20


def suspects_of(lineup):
    if lineup["kind"] == "visual":
        return visual.suspects(lineup["samples"])
    return patterns.suspects(lineup["samples"], lineup["brief"], lineup["kind"])


def describe(pattern, runs):
    others = [w for w in pattern["words"] if w != pattern["label"]]
    also = f"  (also {', '.join(others)})" if others else ""
    return f"{pattern['label']}: {pattern['count']} of {runs} runs{also}"


def show(lineup):
    runs = len(lineup["samples"])
    print(f"{lineup['id']}  \"{lineup['brief']}\"\n{runs} fresh runs of {lineup['model']}, {lineup['date']}\n")
    found = suspects_of(lineup)
    if not found:
        print("no suspects: these runs have nothing in common that the script can see")
    for p in found:
        filled = round(BAR * p["count"] / runs)
        print(f"  {'█' * filled}{'·' * (BAR - filled)}  {describe(p, runs)}")
    if lineup["kind"] != "visual":
        print("\nsaid: " + " | ".join(lineup["samples"]))


def do_list(_):
    for lineup in store.every():
        print(f"{lineup['id']:28} {lineup['kind']:7} {len(lineup['samples']):3} runs  {lineup['model']}")
    return CLEAR


def do_find(args):
    found = store.find(args.brief, args.kind)
    if not found:
        print("no lineup for this brief yet; measure one with: suspects.py sample \"<brief>\"")
        return NOT_FOUND
    show(found[0])
    for other in found[1:]:
        print(f"see also: {other['id']}")
    return CLEAR


def do_show(args):
    show(store.load(args.id))
    return CLEAR


def candidate_of(args):
    if args.file:
        try:
            with open(args.file, encoding="utf-8") as f:
                return f.read()
        except (OSError, UnicodeDecodeError) as error:
            raise store.LineupError(f"could not read {args.file}: {error}") from error
    return " ".join(args.answer)


def nothing(reason):
    print(f"NOTHING TO COMPARE: {reason}")
    return NOTHING


def check_visual(answer, lineup):
    if not visual.is_markup(answer):
        return nothing("the answer is not SVG or HTML")
    result = visual.compare(answer, lineup["samples"])
    if not result["known"]:
        return nothing("the runs in this lineup share no visual marks")
    runs = len(lineup["samples"])
    print(f"shares {len(result['shared'])} of {len(result['known'])} usual marks")
    for p in result["shared"]:
        print(f"  {describe(p, runs)}")
    print("SUSPECT: this is the usual look" if result["same_look"] else "CLEAR")
    return MATCH if result["same_look"] else CLEAR


def do_check(args):
    lineup = store.load(args.id)
    answer = candidate_of(args)
    if not answer.strip():
        raise store.LineupError("nothing to check; pass the answer or --file")
    if lineup["kind"] == "visual":
        return check_visual(answer, lineup)
    if not patterns.words(answer):
        return nothing("the answer has no words")
    if not suspects_of(lineup):
        return nothing("the runs in this lineup have nothing in common")
    hits = patterns.compare(answer, lineup["samples"], lineup["brief"], lineup["kind"])
    runs = len(lineup["samples"])
    used = [h for h in hits if h["type"] == "word"]
    print(f"SUSPECT: {answer.strip()}" if used else f"CLEAR: {answer.strip()}")
    for h in used:
        print(f"  {describe(h, runs)}")
    for h in hits:
        if h["type"] == "shape":
            print(f"  note, common shape: {describe(h, runs)}")
    return MATCH if used else CLEAR


def id_for(args):
    return store.free_id(args.id or store.default_id(args.brief, args.kind), args.force)


def record(args, lineup_id, samples, model, runner):
    lineup = {
        "id": lineup_id,
        "brief": args.brief.strip(), "kind": args.kind, "model": model, "runner": runner,
        "date": time.strftime("%Y-%m-%d"), "samples": samples,
    }
    path = store.save(lineup)
    show(lineup)
    print(f"\nsaved to {path}")
    return CLEAR


def runners_for(args):
    if args.cmd:
        return ["custom"]
    installed = sampler.available()
    if args.runner and args.runner not in installed:
        raise sampler.SampleError(f"the {args.runner} command is not installed")
    if not installed:
        raise sampler.SampleError("no claude or codex command found; pass --cmd 'your-tool {prompt}'")
    return [args.runner] if args.runner else installed


def do_sample(args):
    if args.n < 2:
        raise sampler.SampleError("--n must be 2 or more")
    lineup_id = id_for(args)
    for runner in runners_for(args):
        parts = sampler.template(runner, args.model, args.cmd)
        samples, errors = sampler.sample(args.brief, args.kind, parts, args.n)
        for error in sorted(set(errors)):
            print(f"{runner}: {errors.count(error)} of {args.n} runs failed: {error}", file=sys.stderr)
        if len(samples) >= 2:
            return record(args, lineup_id, samples, args.model or f"{runner} default model", runner)
    raise sampler.SampleError("fewer than 2 runs worked, so nothing was saved")


def do_add(args):
    lineup_id = id_for(args)
    samples = [line.strip() for line in sys.stdin.read().splitlines() if line.strip()]
    return record(args, lineup_id, samples, args.model, "by hand")


def do_validate(args):
    files = args.paths or store.paths(store.SHIPPED)
    wrong = 0
    for path in files:
        try:
            lineup = store.read(path)
            if not args.paths and os.path.basename(path) != f"{lineup['id']}.json":
                raise store.LineupError(f"{path}: the file name must match the id")
        except store.LineupError as error:
            wrong += 1
            print(error)
    print(f"{len(files) - wrong} of {len(files)} lineups are valid")
    return MATCH if wrong else CLEAR


def parser():
    top = argparse.ArgumentParser(prog="suspects.py", description=__doc__)
    sub = top.add_subparsers(dest="action", required=True)

    def command(name, run, about):
        made = sub.add_parser(name, help=about)
        made.set_defaults(run=run)
        return made

    command("list", do_list, "list every lineup")
    find = command("find", do_find, "find a lineup that fits a brief")
    find.add_argument("brief")
    find.add_argument("--kind", choices=store.KINDS, help="guessed from the brief when left out")
    command("show", do_show, "show one lineup").add_argument("id")
    check = command("check", do_check, "check an answer: exit 0 clear, 1 suspect, 4 nothing to compare")
    check.add_argument("id")
    check.add_argument("answer", nargs="*")
    check.add_argument("--file", help="read the answer from a file, for SVG, HTML or long text")
    sample = command("sample", do_sample, "ask a model many times and save what it says")
    sample.add_argument("--n", type=int, default=8, help="how many fresh runs (default 8)")
    sample.add_argument("--runner", choices=sorted(sampler.RUNNERS))
    sample.add_argument("--cmd", help="any other command, with {prompt} where the brief goes")
    sample.add_argument("--model", default="")
    add = command("add", do_add, "save samples you collected yourself, one per line on stdin")
    add.add_argument("--model", required=True)
    for made in (sample, add):
        made.add_argument("brief")
        made.add_argument("--kind", choices=store.KINDS, default="name")
        made.add_argument("--id")
        made.add_argument("--force", action="store_true", help="replace a lineup that has this id")
    command("validate", do_validate, "check lineup files").add_argument("paths", nargs="*")
    return top


def main():
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args()
    try:
        return args.run(args)
    except (store.LineupError, sampler.SampleError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return FAILED
    except Exception as error:  # exit code 1 means "suspect", so a crash must never use it
        print(f"unexpected {type(error).__name__}: {error}", file=sys.stderr)
        return FAILED


if __name__ == "__main__":
    sys.exit(main())
