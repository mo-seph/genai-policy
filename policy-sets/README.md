# Policy sets: the format

Each folder here is one policy set. A folder whose name starts with `_` (like `_example`) is built only when named explicitly, so it never appears on the site. Copy `_example/` to start a new set.

```
policy-sets/
  references.bib     shared bibliography (exported from Zotero; do not edit by hand)
  my-set/
    policy.md        required
    process.md       optional: how the set was made
    my-set.bib       optional: references not in the shared file (any name ending .bib)
```

## policy.md

```markdown
---
title: Generative AI in postgraduate design education
description: |
  One or two sentences for the list of sets.
version: "1.0"
date: 2026-12-04
views:
  short: [skills-deskilling, assess-detection, equity-access]
---

Introduction: everything before the first ## heading appears at the top of the page.

## Area                                         <- groups concerns; no id needed

### Concern {#skills-deskilling}                <- a card; id required

One or two paragraphs on the tension. Lists, links, emphasis and
citations all work here.

#### Response label {#skills-phase-gated}       <- a dropdown option; id required

The first paragraph states the position on its own terms. It is reused
as the summary, so keep it short and make it make sense out of context.

##### Supporting

Evidence and arguments for this position, with citations [@iranmanesh2026].

##### Dissenting

Evidence and arguments against it [@curtis2025; @dawson2024, p. 1010].

##### Implementation

What putting it into practice involves: policies that already do it, steps, costs.
```

### Rules

- Put the title in the front matter, not in a `#` heading.
- Every concern (`###`) and response (`####`) ends with an id: `{#lower-case-words-with-hyphens}`. Ids must be unique within the set.
- **Never change or reuse an id once a set is published.** Saved choices and collected data refer to ids, not to positions or wording. You can reword, reorder or move things freely, as long as the id stays the same.
- Each response starts with a paragraph (the position statement).
- `#####` headings are only `Supporting`, `Dissenting` or `Implementation`. Each is optional, and they can appear in any order.
- Every citation key must be in `references.bib` or in one of the set's own `.bib` files.

The build checks all of these, but it does not refuse to build when one is broken. A page that mostly works is more useful than none. It reports a warning and carries on:

- A citation it can't find shows on the page as `key?`.
- A missing or repeated id gets a stand-in, so the dropdown still works. Stand-ins are not stable, so add a real id.

It also warns about:

- a response label over 60 characters (labels are dropdown options and get cut off on phones);
- a first paragraph over 80 words;
- a concern with fewer than 3 or more than 8 responses;
- a reference with no DOI or URL.

A set is left off the site only if pandoc cannot read it at all, which is usually a mistake in the front matter.

### Views

`views` in the front matter names subsets of concerns, by id, for shorter sessions. They show up on the list of sets, and a link can open one with `#view=<name>`. Use a view rather than a copy of the set, so the short version never drifts away from the full one.

## Citations and bibliographies

Cite with pandoc's syntax: `[@key]`, `[@a; @b]`, `[@key, p. 4]`, or `@key says…` in running text. Citations appear in author–date form, link to a reference list under each response, and each entry links to its DOI or URL.

The set is built with the shared `references.bib` **plus** every `.bib` file in the set's own folder:

- Cite anything in the shared file directly; there is no need to copy it.
- Put references that are not in the shared file in your own `.bib`. Give each one a DOI where it has one, or a URL.
- A key in your file must not redefine a key in the shared file. If the same work is already there, cite that key.
- Policy documents and web pages are references too: author = the institution, plus title, year, URL and the date you accessed it. Web pages move, so add an archived copy (for example from the Wayback Machine) in the `note` field.

The shared `references.bib` is exported from the maintainers' Zotero collection, so edits to it would be overwritten. If a reference from your set belongs in the shared file, say so in your pull request.

## process.md

This is optional but encouraged. It appears on the site as "How this set was made": who wrote the set and when, what it was written for, where the concerns and responses came from, and how it has changed between versions. It can use citations too.
