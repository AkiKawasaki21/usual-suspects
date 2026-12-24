"""Ask a model the same thing many times, each time in a fresh session with none of your settings."""
import os
import re
import shlex
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

ENDING = {
    "name": " Reply with only the name, nothing else.",
    "text": " Reply with only the text, nothing else.",
    "visual": " Reply with only the complete SVG or HTML code, nothing else.",
}
RUNNERS = {
    "claude": (["claude"], [
        "-p", "--setting-sources", "", "--tools", "", "--strict-mcp-config", "--no-session-persistence",
        "--disable-slash-commands", "--system-prompt", "You are a helpful assistant."]),
    "codex": (["codex", "exec"], [
        "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--sandbox", "read-only", "-"]),
}
TIMEOUT = 300
PARALLEL = 4
PLACE = "{prompt}"
MODEL = re.compile(r"[\w.][\w.:/@-]*")
FENCE = re.compile(r"```[\w-]*[ \t]*\n(.*?)\n?```", re.DOTALL)
BOLD = re.compile(r"\*\*(.+?)\*\*")
LIST_MARK = re.compile(r"^(?:#+|[-*•]|\d+[.)])\s+")
LABEL = re.compile(r"^(?:\w+\s+){0,2}name\s*:\s*", re.IGNORECASE)


class SampleError(Exception):
    pass


def available():
    return [name for name in RUNNERS if shutil.which(name)]


def custom_template(custom):
    is_windows = os.name == "nt"
    parts = [p.strip('"') if is_windows else p for p in shlex.split(custom, posix=not is_windows)]
    if not any(PLACE in p for p in parts):
        raise SampleError(f"--cmd needs {PLACE} where the brief should go")
    if is_windows and (shutil.which(parts[0]) or parts[0]).lower().endswith((".cmd", ".bat")):
        raise SampleError("--cmd cannot start a .cmd or .bat file, because Windows would run parts of the brief")
    return parts


def template(runner, model, custom):
    if model and not MODEL.fullmatch(model):
        raise SampleError(f"'{model}' is not a model name")
    if custom:
        return custom_template(custom)
    start, options = RUNNERS[runner]
    return [*start, *(["--model", model] if model else []), *options]


def clean_name(body):
    bold = BOLD.search(body)
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    spoken = [line for line in lines if not line.endswith(":")] or lines or [""]
    chosen = bold.group(1) if bold else spoken[0]
    return LABEL.sub("", LIST_MARK.sub("", chosen)).strip("*\"“”`. ")


def clean(text, kind):
    fenced = FENCE.search(text)
    body = (fenced.group(1) if fenced else text).strip()
    return clean_name(body) if kind == "name" else body


def run_once(parts, prompt, kind, folder):
    """Built-in runners read the brief from stdin, so it can never be taken for an option."""
    on_command_line = any(PLACE in p for p in parts)
    command = [shutil.which(parts[0]) or parts[0], *(p.replace(PLACE, prompt) for p in parts[1:])]
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              cwd=folder, timeout=TIMEOUT, input="" if on_command_line else prompt)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        return None, str(error)
    if done.returncode:
        return None, " ".join((done.stderr or done.stdout).split())[:300] or f"exit code {done.returncode}"
    answer = clean(done.stdout, kind)
    return (answer, None) if answer else (None, "the model returned nothing")


def sample(brief, kind, parts, runs):
    prompt = brief.strip() + ENDING[kind]
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(PARALLEL) as pool:
        results = list(pool.map(lambda _: run_once(parts, prompt, kind, folder), range(runs)))
    return [a for a, _ in results if a], [e for _, e in results if e]
