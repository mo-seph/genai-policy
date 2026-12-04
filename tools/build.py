#!/usr/bin/env python3
"""Build the site from policy-sets/ into site/.

    python3 tools/build.py                          # every set -> site/
    python3 tools/build.py policy-sets/_example     # just the named set(s), including _ folders
    python3 tools/build.py --out /some/where        # write somewhere else

Each folder in policy-sets/ that holds a policy.md is one policy set. It is built
with the shared bibliography (policy-sets/references.bib) plus any .bib files in
its own folder. Folders whose names start with "_" are skipped unless named.

Needs pandoc on the PATH (see tools/README.md for the version). Otherwise standard
library only. Exits non-zero if any set has errors.
"""

import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
TEMPLATES = TOOLS / "templates"
SETS_DIR = ROOT / "policy-sets"
MAIN_BIB = SETS_DIR / "references.bib"
DEFAULT_OUT = ROOT / "site"

POLICY_FILE = "policy.md"
PROCESS_FILE = "process.md"
# Pandoc Markdown, adjusted to behave like the Markdown people write in Obsidian or on GitHub:
#   -auto_identifiers     ids come only from an explicit {#id}, so a missing one can be reported
#   -blank_before_header  a heading does not need a blank line before it (otherwise it is
#                         silently swallowed into the paragraph above)
FROM = "markdown-auto_identifiers-blank_before_header"


# --------------------------------------------------------------------------- #
#  Bibliography checks
# --------------------------------------------------------------------------- #

BIB_ENTRY = re.compile(r"@\s*([A-Za-z]+)\s*[{(]\s*([^,\s]+)\s*,")
NOT_ENTRIES = {"comment", "string", "preamble"}


def bib_entries(path):
    """Return ({key: normalised entry text}, [keys defined twice in this file])."""
    text = path.read_text(encoding="utf-8")
    matches = [m for m in BIB_ENTRY.finditer(text) if m.group(1).lower() not in NOT_ENTRIES]
    entries, dups = {}, []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        key = m.group(2)
        if key in entries:
            dups.append(key)
        entries[key] = " ".join(text[m.start():end].split())
    return entries, dups


def has_link(entry_text):
    return re.search(r"\b(doi|url)\s*=", entry_text, re.IGNORECASE) is not None


def check_bibs(set_bibs, main):
    """Check a set's own .bib files against the shared one. Returns (errors, warnings)."""
    errors, warnings = [], []
    known = dict(main)                      # key -> entry text
    origin = {k: MAIN_BIB.name for k in main}
    for bib in set_bibs:
        entries, dups = bib_entries(bib)
        for key in dups:
            errors.append(f"{bib.name}: key '{key}' is defined twice")
        for key, body in entries.items():
            if key in known:
                if known[key] == body:
                    warnings.append(f"{bib.name}: '{key}' repeats an identical entry in {origin[key]}; it can be removed")
                else:
                    errors.append(f"{bib.name}: '{key}' is already defined differently in {origin[key]}; "
                                  f"cite that entry or use a new key")
                continue
            if not has_link(body):
                warnings.append(f"{bib.name}: '{key}' has no doi or url")
            known[key] = body
            origin[key] = bib.name
    return errors, warnings


# --------------------------------------------------------------------------- #
#  Pandoc
# --------------------------------------------------------------------------- #

def rel(path):
    """Path relative to the repository root where possible (pandoc runs from there)."""
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def pandoc_cmd(pandoc, args):
    return subprocess.run([pandoc, *args], capture_output=True, text=True, cwd=ROOT)


def read_meta(pandoc, md_path):
    """Front matter of a Markdown file as a dict (values rendered to HTML strings)."""
    proc = pandoc_cmd(pandoc, [str(md_path), "--from", FROM, "--to", "html5",
                               "--template", str(TEMPLATES / "meta.json")])
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip())
    return json.loads(proc.stdout or "{}")


def sort_messages(stderr):
    """Split pandoc's stderr into (errors, warnings)."""
    errors, warnings = [], []
    for line in stderr.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.search(r"citation (\S+) not found", line)
        if m:
            errors.append(f"citation '@{m.group(1)}' is not in any bibliography")
        elif line.startswith("policy: error:"):
            errors.append(line[len("policy: error:"):].strip())
        elif line.startswith("policy: warning:"):
            warnings.append(line[len("policy: warning:"):].strip())
        elif "error(s) in policy set" in line or line.startswith(("Error running filter", "stack traceback")) \
                or line.startswith(("[C]", "\t", "...")):
            continue                     # pandoc's echo of the filter failure; already reported
        else:
            warnings.append(line)
    return errors, warnings


# --------------------------------------------------------------------------- #
#  Building one set
# --------------------------------------------------------------------------- #

def build_set(set_dir, out_root, pandoc, includes, built, main_bib):
    report = {"id": set_dir.name, "errors": [], "warnings": [], "meta": {}, "process": False}
    policy = set_dir / POLICY_FILE
    if not policy.exists():
        report["errors"].append(f"no {POLICY_FILE} in {set_dir}")
        return report

    set_bibs = sorted(set_dir.glob("*.bib"))
    e, w = check_bibs(set_bibs, main_bib)
    report["errors"] += e
    report["warnings"] += w
    bibs = ([MAIN_BIB] if MAIN_BIB.exists() else []) + set_bibs
    # Relative paths: pandoc copies these into the page metadata, so absolute
    # paths would publish the builder's file system layout.
    bib_args = [a for b in bibs for a in ("--bibliography", rel(b))]

    try:
        meta = read_meta(pandoc, policy)
    except (RuntimeError, json.JSONDecodeError) as exc:
        report["errors"].append(f"could not read front matter: {exc}")
        return report
    report["meta"] = meta
    if not meta.get("title"):
        report["errors"].append("front matter needs a title")

    out_dir = out_root / set_dir.name
    out_dir.mkdir(parents=True, exist_ok=True)
    has_process = (set_dir / PROCESS_FILE).exists()
    report["process"] = has_process

    args = [rel(policy), "--from", FROM, "--to", "html5", "--standalone", "--section-divs",
            "--template", str(TEMPLATES / "policy.html"),
            "--lua-filter", str(TOOLS / "policy.lua"),
            "--citeproc", *bib_args,
            "--metadata", "link-citations=true",
            "--metadata", f"setid={set_dir.name}",
            "--variable", f"built={built}",
            "--include-in-header", str(includes["style"]),
            "--include-after-body", str(includes["app"]),
            "--output", str(out_dir / "index.html")]
    if has_process:
        args += ["--variable", "has-process=true"]
    proc = pandoc_cmd(pandoc, args)
    e, w = sort_messages(proc.stderr)
    report["errors"] += e
    report["warnings"] += w
    if proc.returncode != 0 and not e:
        report["errors"].append(f"pandoc failed:\n{proc.stderr.strip()}")
    if report["errors"]:
        (out_dir / "index.html").unlink(missing_ok=True)   # never publish a page from a broken set

    if has_process:
        args = [rel(set_dir / PROCESS_FILE), "--from", FROM, "--to", "html5", "--standalone",
                "--template", str(TEMPLATES / "page.html"),
                "--citeproc", *bib_args,
                "--metadata", "link-citations=true",
                "--metadata", "reference-section-title=References",
                "--metadata", f"pagetitle=How this set was made",
                "--variable", f"settitle={meta.get('title', set_dir.name)}",
                "--variable", f"built={built}",
                "--include-in-header", str(includes["style"]),
                "--output", str(out_dir / "process.html")]
        proc = pandoc_cmd(pandoc, args)
        e, w = sort_messages(proc.stderr)
        report["errors"] += [f"{PROCESS_FILE}: {x}" for x in e]
        report["warnings"] += [f"{PROCESS_FILE}: {x}" for x in w]
        if proc.returncode != 0 and not e:
            report["errors"].append(f"pandoc failed on {PROCESS_FILE}:\n{proc.stderr.strip()}")
    return report


# --------------------------------------------------------------------------- #
#  Index page
# --------------------------------------------------------------------------- #

def index_card(r):
    meta = r["meta"]
    sid = r["id"]
    bits = [f'<article class="set-card">',
            f'  <h2><a href="{sid}/index.html">{meta.get("title", sid)}</a></h2>']
    if meta.get("description"):
        bits.append(f'  <div class="set-description">{meta["description"]}</div>')
    facts = []
    if meta.get("version"):
        facts.append(f'version {meta["version"]}')
    if meta.get("date"):
        facts.append(str(meta["date"]))
    if r["process"]:
        facts.append(f'<a href="{sid}/process.html">how it was made</a>')
    if facts:
        bits.append(f'  <p class="set-facts">{" · ".join(facts)}</p>')
    views = meta.get("views") or {}
    if isinstance(views, dict) and views:
        links = " ".join(f'<a class="view-link" href="{sid}/index.html#view={name}">{name}</a>' for name in views)
        bits.append(f'  <p class="set-views">Shorter views: {links}</p>')
    bits.append("</article>")
    return "\n".join(bits)


def write_index(out_root, reports, style_css, built):
    listed = [r for r in reports if not r["errors"]]
    sets_html = "\n".join(index_card(r) for r in listed) or "<p>No policy sets have been built.</p>"
    page = (TEMPLATES / "index.html").read_text(encoding="utf-8")
    page = (page.replace("{{STYLE}}", f"<style>\n{style_css}\n</style>")
                .replace("{{SETS}}", sets_html)
                .replace("{{BUILT}}", built))
    (out_root / "index.html").write_text(page, encoding="utf-8")
    (out_root / ".nojekyll").write_text("", encoding="utf-8")


# --------------------------------------------------------------------------- #
#  Main
# --------------------------------------------------------------------------- #

def find_sets(named):
    if named:
        return [Path(p).resolve() for p in named]
    return sorted(p for p in SETS_DIR.iterdir()
                  if p.is_dir() and not p.name.startswith(("_", ".")) and (p / POLICY_FILE).exists())


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the policy-set site with pandoc.")
    ap.add_argument("sets", nargs="*", help="set folders to build (default: every set in policy-sets/)")
    ap.add_argument("--out", "-o", default=str(DEFAULT_OUT), help="output folder (default: site/)")
    ap.add_argument("--pandoc", default="pandoc", help="pandoc executable")
    args = ap.parse_args(argv)

    pandoc = shutil.which(args.pandoc)
    if not pandoc:
        print("pandoc not found: install it (see tools/README.md)", file=sys.stderr)
        return 2
    version = subprocess.run([pandoc, "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    print(f"Using {version}")

    out_root = Path(args.out).resolve()
    if not args.sets and out_root == DEFAULT_OUT and out_root.exists():
        shutil.rmtree(out_root)          # full build: start clean
    out_root.mkdir(parents=True, exist_ok=True)

    main_bib, main_dups = ({}, [])
    status = 0
    if MAIN_BIB.exists():
        main_bib, main_dups = bib_entries(MAIN_BIB)
        for key in main_dups:
            print(f"error: {MAIN_BIB.name}: key '{key}' is defined twice", file=sys.stderr)
            status = 1

    built = datetime.date.today().isoformat()
    style_css = (TEMPLATES / "style.css").read_text(encoding="utf-8")
    app_js = (TEMPLATES / "app.js").read_text(encoding="utf-8")

    reports = []
    with tempfile.TemporaryDirectory() as tmp:
        includes = {"style": Path(tmp) / "style.html", "app": Path(tmp) / "app.html"}
        includes["style"].write_text(f"<style>\n{style_css}\n</style>\n", encoding="utf-8")
        includes["app"].write_text(f"<script>\n{app_js}\n</script>\n", encoding="utf-8")
        for set_dir in find_sets(args.sets):
            reports.append(build_set(set_dir, out_root, pandoc, includes, built, main_bib))

    write_index(out_root, reports, style_css, built)

    for r in reports:
        state = "FAILED" if r["errors"] else "ok"
        print(f"\n{r['id']}: {state}")
        for e in r["errors"]:
            print(f"  error: {e}")
        for w in r["warnings"]:
            print(f"  warning: {w}")
        if r["errors"]:
            status = 1
    if not reports:
        print("No policy sets found.")
    print(f"\nSite written to {out_root}")
    return status


if __name__ == "__main__":
    sys.exit(main())
