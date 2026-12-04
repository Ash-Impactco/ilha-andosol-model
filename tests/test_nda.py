"""NDA guard: no quarry, company or personal names and no raw feedstock values in anything
that is tracked by git (or about to be), in the explorer HTML or in the PDF report.

The list of forbidden strings and the raw values are read at run time from data/raw/
(gitignored), so this file itself contains none of them. If data/raw is absent (for
example on a fresh clone without the private inputs) the test is skipped.

Three kinds of value are looked for: distinctive values (1.0 and above) anywhere; any value
next to its oxide name; and any value at all, however small, on a line that talks about the
analysis values or about this scan. The last rule exists because a note explaining a false
alarm once quoted the number that caused it (DECISIONS D11). A failure names the file, the
line and the kind of match, never the matched text, so that a test log cannot leak either.
"""
import functools
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
FORBIDDEN = RAW / "private" / "forbidden_strings.txt"
OXIDES = RAW / "local" / "quarry_oxides.txt"
TEXT_SUFFIXES = {".md", ".py", ".csv", ".json", ".yaml", ".yml", ".txt", ".html", ".js", ".css", ".gitignore", ".cfg", ".toml", ".svg", ".sh"}


def _candidate_files():
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    files = [ROOT / f for f in out if f]
    extra = [ROOT / "report" / "interactive" / "explorer.html"]
    site = ROOT / "site"                       # generated (tracked since D25): it is what gets hosted, so scan every file in it
    if site.is_dir():
        extra += [f for f in site.rglob("*") if ".vercel" not in f.parts]
    return [f for f in dict.fromkeys(files + extra) if f.exists() and f.is_file()]


def _forbidden_patterns():
    pats = []
    for s in FORBIDDEN.read_text(encoding="utf-8").splitlines():
        s = s.strip()
        if not s:
            continue
        if re.match(r"^[\w ]+$", s):
            pats.append((s, re.compile(r"(?<!\w)" + re.escape(s) + r"(?!\w)")))
        else:
            pats.append((s, re.compile(re.escape(s))))
    return pats


def _raw_value_patterns():
    """Distinctive raw oxide values exactly as written in the NDA analysis (4+ characters)."""
    txt = OXIDES.read_text(encoding="utf-8")
    first = txt.split("| **Oxide Name**")[1] if "| **Oxide Name**" in txt else txt
    vals = set(re.findall(r"\|\s*([0-9]+\.[0-9]{2})\s*\|", first))
    # values below 1.0 are too generic to flag on their own: they collide with ordinary model
    # outputs such as a statistical power. They are caught next to their oxide name instead (D11).
    vals = {v for v in vals if len(v) >= 4 and float(v) >= 1.0 and v not in {"1.00", "2.00"}}
    return [(v, re.compile(r"(?<![\d.])" + re.escape(v) + r"(?![\d])")) for v in sorted(vals)]


def _oxide_context_patterns():
    """Raw values rounded to one decimal and written next to their oxide name, which the
    exact-value patterns above would miss. Also the supplier's declared organic carbon."""
    import math
    txt = OXIDES.read_text(encoding="utf-8")
    first = txt.split("| **Oxide Name**")[1] if "| **Oxide Name**" in txt else txt
    pats = []
    seen = set()
    for oxide, value in re.findall(r"\|\s*[^|]+\|\s*([A-Za-z0-9]+)\s*\|\s*([\d.]+)\s*\|", first):
        if oxide in seen or not re.match(r"^[A-Z][a-z]?\d?O\d?$|^[A-Z][a-z]?\d?[A-Z][a-z]?\d?O\d$", oxide):
            continue
        seen.add(oxide)
        v = float(value)
        if v <= 0:
            continue
        if v < 0.5:     # small values: only the exact two-decimal form next to the oxide name
            if oxide == "CO2":      # "CO2" is everywhere in this project as the gas (t CO2 per ha)
                continue
            variants = {f"{v:.2f}"}
        else:
            variants = {f"{v:.2f}", f"{v:.1f}", f"{math.floor(v * 10) / 10:.1f}", f"{math.ceil(v * 10) / 10:.1f}"}
        name = re.sub(r"\d", lambda m: f"[{m.group()}{chr(0x2080 + int(m.group()))}]", oxide)
        for var in variants:
            num = r"(?<![\d.])" + re.escape(var) + r"(?![\d])"
            pats.append((f"{oxide}~{var}", re.compile(name + r"[^\n\d]{0,20}" + num)))
            pats.append((f"{var}~{oxide}", re.compile(num + r"[^\n\d]{0,12}" + name)))
    dop = RAW / "local" / "quarry_dop.txt"
    if dop.exists():
        m = re.search(r"C TOC\s*([0-9.]+)\s*%", dop.read_text(encoding="utf-8"))
        if m:
            num = r"(?<![\d.])" + re.escape(m.group(1)) + r"(?![\d])"
            pats.append(("TOC~declared", re.compile(r"(?i)\bTOC\b[^\n\d]{0,25}" + num)))
    return pats


META_LINE = re.compile(r"(?i)collid|raw[- ]values?|raw oxide|analysis values?")


def _meta_patterns():
    """Every two-decimal value of the analysis, however small. Used only on lines that talk about the analysis
    values or about this scan (META_LINE): such a line must not quote one, not even as an example."""
    txt = OXIDES.read_text(encoding="utf-8")
    first = txt.split("| **Oxide Name**")[1] if "| **Oxide Name**" in txt else txt
    vals = set(re.findall(r"\|\s*([0-9]+\.[0-9]{2})\s*\|", first)) - {"0.00", "1.00", "2.00"}
    return [re.compile(r"(?<![\d.])" + re.escape(v) + r"(?![\d])") for v in sorted(vals)]


def _kind(label):
    """What sort of match a pattern label stands for; the label itself is never printed."""
    if "~" in label:
        return "value next to its oxide name"
    if re.fullmatch(r"[0-9]+\.[0-9]+", label):
        return "raw value"
    return "name on the private list"


@functools.lru_cache(maxsize=1)
def _history_texts():
    """Every blob reachable from any ref, plus all commit messages."""
    objs = subprocess.run(["git", "rev-list", "--all", "--objects"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    blobs = {}
    for line in objs:
        parts = line.split(" ", 1)
        if len(parts) == 2 and parts[1]:
            blobs.setdefault(parts[0], parts[1])
    texts = []
    for sha, path in blobs.items():
        r = subprocess.run(["git", "cat-file", "-p", sha], cwd=ROOT, capture_output=True)
        if r.returncode == 0 and b"\0" not in r.stdout[:4096]:
            texts.append((f"history:{path}@{sha[:8]}", r.stdout.decode("utf-8", errors="ignore")))
    msgs = subprocess.run(["git", "log", "--all", "--format=%H%n%B"], cwd=ROOT, capture_output=True, text=True).stdout
    texts.append(("history:commit-messages", msgs))
    return texts


def _all_patterns():
    pats = _forbidden_patterns()
    if OXIDES.exists():
        pats += _raw_value_patterns() + _oxide_context_patterns()
    return pats


DATA_BLOCK = re.compile(r'(<script id="data" type="application/json">)(.*?)(</script>)', re.S)
OXIDE_KEY = re.compile(r'"[^"]*(?:[A-Z][a-z]?\d?O\d?|wt_?pct|wt%|ppm)[^"]*"\s*:')


def _scan(texts, patterns):
    """Exact-value and name patterns on all text. The explorer's embedded numeric data block (thousands of model
    numbers, no oxide labels) is checked with the name and oxide-context patterns and for oxide-like keys only:
    an unlabelled number in a model-output array cannot disclose an analysis value, and exact two-decimal
    matching there gives chance collisions (DECISIONS D11 addendum)."""
    context_or_name = [(lab, pat) for lab, pat in patterns if "~" in lab or not re.fullmatch(r"[0-9]+\.[0-9]+", lab)]
    meta = _meta_patterns() if OXIDES.exists() else []
    hits = []
    for name, text in texts:
        blocks = DATA_BLOCK.findall(text) if name.endswith(".html") or ".html@" in name else []
        body = DATA_BLOCK.sub(r"\1\3", text) if blocks else text
        for label, pat in patterns:
            m = pat.search(body)
            if m:
                line = body[:m.start()].count("\n") + 1
                hits.append(f"{name}:{line}: {_kind(label)}")
        if meta and META_LINE.search(body):
            for i, line in enumerate(body.split("\n"), 1):
                if META_LINE.search(line) and any(pat.search(line) for pat in meta):
                    hits.append(f"{name}:{i}: value quoted on a line about the analysis or this scan")
        for _, block, _ in blocks:
            for label, pat in context_or_name:
                if pat.search(block):
                    hits.append(f"{name}:data-block: {_kind(label)}")
            k = OXIDE_KEY.search(block)
            if k:
                hits.append(f"{name}:data-block: oxide-like key")
    return hits


@pytest.mark.skipif(not FORBIDDEN.exists(), reason="private forbidden-strings list not present")
def test_no_forbidden_names_or_raw_values_in_tracked_files():
    texts = []
    for f in _candidate_files():
        if f.suffix.lower() in TEXT_SUFFIXES or f.name == ".gitignore":
            texts.append((str(f.relative_to(ROOT)), f.read_text(encoding="utf-8", errors="ignore")))
    hits = _scan(texts, _all_patterns())
    assert not hits, "NDA check failed:\n" + "\n".join(hits)


@pytest.mark.skipif(not FORBIDDEN.exists(), reason="private forbidden-strings list not present")
def test_no_forbidden_names_or_raw_values_in_git_history():
    hits = _scan(_history_texts(), _all_patterns())
    assert not hits, "NDA check failed in git history:\n" + "\n".join(hits[:40])


@functools.lru_cache(maxsize=1)
def _pdf_texts():
    """The text of every PDF that is published: the report and its copy in site/."""
    import pdfplumber
    out = []
    for p in list((ROOT / "report").glob("*.pdf")) + list((ROOT / "site").rglob("*.pdf")):
        with pdfplumber.open(p) as pdf:
            out.append((str(p.relative_to(ROOT)), "\n".join((pg.extract_text() or "") for pg in pdf.pages)))
    return tuple(out)


@pytest.mark.skipif(not FORBIDDEN.exists(), reason="private forbidden-strings list not present")
def test_no_forbidden_names_or_raw_values_in_pdf():
    texts = _pdf_texts()
    if not texts:
        pytest.skip("no PDF report built yet")
    hits = _scan(list(texts), _all_patterns())
    assert not hits, "NDA check failed in PDF:\n" + "\n".join(hits)


ALLOWED_REMOTE = re.compile(r"^(https://github\.com/|git@github\.com:)[A-Za-z0-9_.-]+/ilha-andosol-model(\.git)?$")


def test_raw_data_is_ignored_and_only_the_one_remote():
    """data/raw stays out of git, and the only remote allowed is 'origin' at the repository ilha-andosol-model.

    Until 4 December 2026 no remote at all was allowed (DECISIONS.md, D24). The repository was private at first and is
    public since D28 by the owner's decision. Who can read it cannot be checked without the network: tools/pre-push
    asks GitHub before every push and refuses unless the answer is the visibility on record.
    """
    r = subprocess.run(["git", "check-ignore", "-q", "data/raw/local/quarry_oxides.txt"], cwd=ROOT)
    assert r.returncode == 0, "data/raw is not gitignored"
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout
    assert "data/raw/" not in tracked
    listing = subprocess.run(["git", "remote", "-v"], cwd=ROOT, capture_output=True, text=True).stdout
    for line in listing.splitlines():
        name, url = line.split()[:2]
        assert name == "origin" and ALLOWED_REMOTE.match(url), (
            f"the git remote '{name}' is not the repository ilha-andosol-model; "
            "this project may be pushed there and nowhere else")


def _identifier_pattern():
    """The owner's account names and address, this machine's folder names and hosting identifiers, as one pattern.
    The names are read from git and from the machine at run time, so none of them is written in this file."""
    needles = set()
    url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    m = re.match(r"^(?:https://github\.com/|git@github\.com:)([^/]+)/", url)
    if m:
        needles.add(m.group(1))
    for key in ("user.name", "user.email"):
        v = subprocess.run(["git", "config", "--global", key], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        needles.update({v, v.split("@")[0]})
    needles.update({Path.home().name, str(Path.home())})
    parts = [re.escape(n.lower()) for n in sorted(needles) if len(n) >= 4]
    parts += [r"(?:prj|team|dpl)_[a-z0-9]{16,}", r"/users/[a-z0-9._-]+/", r"/home/[a-z0-9._-]+/", r"[a-z0-9-]+-projects\.vercel\.app"]
    return re.compile("|".join(parts))


def test_nothing_published_names_the_owners_accounts_or_this_machine():
    """While the repository is public (DECISIONS D28) every tracked file and the whole history can be read by anyone.
    None of it may hold the owner's account names or address, a folder path of this machine or a hosting identifier.
    The commit author is not part of this check: it is the owner's own choice (D27). A failure names the file and
    the kind of match, never the matched text."""
    pat = _identifier_pattern()
    what = "an account name, an address, a local folder path or a hosting identifier"
    hits = [f"{f.relative_to(ROOT)}: {what}" for f in _candidate_files() if pat.search(f.read_bytes().decode("latin-1").lower())]
    hits += [f"{name}: {what}, in the history" for name, text in _history_texts() if pat.search(text.lower())]
    hits += [f"{name}: {what}, in the PDF text" for name, text in _pdf_texts() if pat.search(text.lower())]
    assert not hits, "published material would identify the owner's accounts or this machine:\n" + "\n".join(hits[:40])


@pytest.mark.parametrize("case", ["no answer", "the other visibility"])
def test_push_guard_refuses_unless_github_reports_the_visibility_on_record(tmp_path, case):
    """tools/pre-push must stop when GitHub gives no answer, or reports the other visibility than the owner's decision
    on record (tools/repository_visibility, DECISIONS D28). gh is replaced by a stand-in, so nothing touches the
    network. The matching case is left out on purpose: the guard would then go on to run this very file."""
    record = (ROOT / "tools" / "repository_visibility").read_text(encoding="utf-8").split("\n")[0].strip()
    assert record in ("public", "private")
    answer = "" if case == "no answer" else ("true" if record == "public" else "false")
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "gh").write_text('#!/bin/sh\nprintf "%s\\n" "$FAKE_GH_ANSWER"\n', encoding="utf-8")
    (fake / "gh").chmod(0o755)
    env = dict(os.environ, PATH=f"{fake}{os.pathsep}{os.environ['PATH']}", FAKE_GH_ANSWER=answer)
    r = subprocess.run(["sh", str(ROOT / "tools" / "pre-push"), "origin", "https://github.com/someone/ilha-andosol-model.git"],
                       cwd=ROOT, env=env, capture_output=True, text=True)
    assert r.returncode == 1 and "nothing was pushed" in r.stderr, r.stderr

