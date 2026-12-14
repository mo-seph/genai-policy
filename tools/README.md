# Build tools

`build.py` turns each folder in `policy-sets/` into a page in `site/`, and writes `site/index.html` listing the sets.

```bash
python3 tools/build.py                          # every set (folders not starting with _)
python3 tools/build.py --open                   # ... then open the site in your browser
python3 tools/build.py policy-sets/a policy-sets/b
python3 tools/build.py --out /tmp/preview
python3 tools/build.py --strict                 # exit 1 on any warning
```

**Problems are warnings, not failures.** The aim is that something always gets published. The build exits 0 and every set that pandoc can read gets a page, with stand-ins where something is broken. A set is left out only if pandoc cannot read it at all. `--strict` makes any warning or left-out set exit 1, for anyone who wants a hard check.

Under GitHub Actions (`GITHUB_ACTIONS=true`), each warning is also printed as an annotation. It shows on the commit, on the pull request's changed files and in its checks. A summary table is written to the run's summary page. That is the feedback to whoever pushed; the site is published regardless.

## Requirements

- Python 3.8 or later, standard library only.
- **pandoc 2.19.2**. This is the version pinned in `.github/workflows/site.yml`. A different local version usually works, but if the citations look different from the published site, the version is the first thing to check. Change the two together.

## What happens for each set

1. **Bibliographies.** The build reads `policy-sets/references.bib` and the set's own `.bib` files. It warns about a key defined twice, a set's key that redefines a shared key with different details, and an entry with no `doi` or `url`.
2. **Front matter.** pandoc reads the YAML front matter. If it has no `title`, the folder name is used. If pandoc cannot read the file at all, the set is left out.
3. **Page.** pandoc runs with:
   - Markdown input with automatic heading ids off, so only explicit `{#id}`s count, and with headings allowed straight after a paragraph, as in Obsidian and on GitHub;
   - `policy.lua`, which checks the heading structure and ids, gives a missing or repeated id a stand-in so the page still works, and adds the reference-list placeholder;
   - `--citeproc` with the bibliographies; an unknown citation key shows as `key?` and is reported;
   - `--section-divs`, so each heading's content becomes a nested `<section>`;
   - `templates/policy.html`, with `style.css` and `app.js` inlined.
4. **Process page.** `process.md`, if present, becomes `process.html` using `templates/page.html`.

## The page

The built page is plain HTML from pandoc, with sections nested as area → concern → response → part. `templates/app.js` turns that into the interface when the page loads:

- one dropdown per concern, which shows the chosen response;
- each response gets its own reference list, copied from the full list, which is folded away at the foot of the page;
- choices are stored in `localStorage` as concern id → response id, under a key made of the set name and the workshop code;
- `#view=<name>` keeps only the concerns listed under that view in the front matter, and `#ws=<code>` shows a workshop code;
- a summary of chosen positions can be copied as text or printed.

Without JavaScript the page still reads as a complete document. It makes no network requests and loads nothing from other sites.

## Files

| File | Role |
|---|---|
| `build.py` | Runs everything and reports errors and warnings |
| `policy.lua` | pandoc filter: structure and id checks, reference-list placeholder |
| `templates/policy.html` | pandoc template for a set's page |
| `templates/page.html` | pandoc template for `process.md` |
| `templates/index.html` | list of sets (filled in by `build.py`) |
| `templates/meta.json` | pandoc template that outputs only the front matter, as JSON |
| `templates/style.css`, `templates/app.js` | look and behaviour, inlined into every page |
