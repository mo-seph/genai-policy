# Instructions for AI coding agents

This file is for AI agents (Claude Code and others) working on this repository on someone's behalf. Read [CONTRIBUTING.md](CONTRIBUTING.md), [policy-sets/README.md](policy-sets/README.md) and [tools/README.md](tools/README.md) first; they hold the rules. This file adds what agents in particular get wrong.

## Content

- **The wording of a policy set is research material.** Do not reword, reorder, "tidy", summarise or restyle the content of any `policy.md` unless the person you are working for asked for that specific change. Keep a content change in its own commit, separate from tool changes.
- **Never change, regenerate or reuse an id** (`{#...}`). When you add a concern or response, give it a new id that describes it, in lower-case words with hyphens.
- **Never invent a reference.** Do not write a citation key, author, title, year, DOI or URL that you have not taken from a source you actually read. Do not guess a DOI. If a claim needs a source you cannot find, leave the claim out or mark it in your summary for the human to resolve.
- Do not edit `policy-sets/references.bib`. It is generated from Zotero. Add new references to a `.bib` file in the set's folder.
- When writing a new response, its first paragraph must state the position on its own. Put evidence for it under `##### Supporting`, the strongest case against it under `##### Dissenting`, and how it is done under `##### Implementation`.

## Tools and pages

- The built page must work offline from a single file. Do not add network requests, analytics, web fonts, CDN scripts or a front-end framework.
- The build uses Python's standard library plus pandoc. Ask before adding any other dependency.
- `site/` is generated. Never edit it, and never commit it.
- Do not collect personal data. Do not add name or email fields.

## Before you finish

- Run `python3 tools/build.py`. The build always produces pages, so a clean exit proves nothing: read the warnings. Fix those your change introduced, and report any that remain rather than silencing them. Never "fix" an unresolved citation by inventing a reference.
- If you changed `tools/templates/app.js` or the templates, open the built page in a browser and check that the dropdowns, reference lists and summary still work, with no console errors.
- Do not push, open a pull request, or change repository settings unless asked to.
