# Contributing

Thank you for helping. The policy sets are research material: their wording, and which positions they include, matter. So changes go through review, and the history of every set stays public.

## Ways to contribute

**Suggest something.** Open an issue: a missing concern, a response nobody holds, a citation that is wrong, a better source, a policy that already does what a response describes. You do not need to write the change yourself.

**Edit an existing set.** Open the set's `policy.md` on GitHub, click the pencil icon, make your change and propose it. That opens a pull request. The build checks it automatically. If a citation or heading is wrong, it shows a warning on the pull request: look under "Checks", or at the annotations on the changed file.

**Add a new set.** Alternative framings, versions for other disciplines or education levels, and shorter sets for particular groups are all welcome.

1. Copy `policy-sets/_example/` to `policy-sets/<short-name>/`.
2. Write `policy.md` in the format described in [policy-sets/README.md](policy-sets/README.md).
3. Put any references that are not already in `policy-sets/references.bib` into a `.bib` file in your folder.
4. Write `process.md`: who made the set, for what, and how.
5. Open a pull request.

If you only need a shorter version of an existing set, add a **view** to its front matter instead of copying it.

## Things to keep to

- **Never change an id** (`{#...}` at the end of a heading) once a set is published. Wording, order and position can all change; ids cannot, because saved choices and collected data refer to them. A new response gets a new id. A retired response's id is not reused.
- **Every claim about evidence or practice needs a citation** that the reader can follow, with a DOI where one exists. Do not cite something you have not seen.
- **State positions fairly.** Each response should be stated so that someone who holds it would recognise it, and its Dissenting part should be the strongest case against it, not a straw man.
- **Keep the first paragraph of each response short.** It is reused on its own as the summary.
- **Do not edit `policy-sets/references.bib`.** It is exported from the maintainers' Zotero collection and would be overwritten. Use a `.bib` in your set's folder.
- Write in British English, to match the existing sets.

## Previewing locally

You need Python 3 and [pandoc](https://pandoc.org/installing.html):

```bash
python3 tools/build.py policy-sets/<your-set> --open
```

This builds the set and opens it in your browser, exactly as it will look when published. Warnings are printed in the terminal and name the heading, id or citation they concern. Please fix the ones your change introduced before opening a pull request.

## Changing the tools

Changes to `tools/` are welcome too. Keep the built pages self-contained: no external scripts, fonts or analytics, and no network requests. Keep the build to Python's standard library plus pandoc. See [tools/README.md](tools/README.md).

## Agents

If you use an AI coding agent on this repository, point it at [CONTRIB-CLAUDE.md](CONTRIB-CLAUDE.md). You remain responsible for what it submits, and especially for every citation.
