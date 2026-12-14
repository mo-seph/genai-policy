# Generative AI policy positions

A tool for working out a position on generative AI in teaching. Each **policy set** lays out the concerns people raise about AI in education. For each concern it gives several possible policy responses, with the evidence that supports each one, the arguments against it, and notes on how to put it into practice. You pick the response closest to your own position on each concern and keep the summary.

It is meant to open up discussion between students and educators, for example in a workshop, rather than to produce a compliance document.

**Use it:** <https://mo-seph.github.io/genai-policy/>

## How it is put together

```
policy-sets/
  references.bib          shared bibliography for every set
  <set>/
    policy.md             the set: areas, concerns, responses (Markdown)
    *.bib                 extra references this set needs (optional)
    process.md            how the set was made, and by whom (optional)
tools/
  build.py                runs pandoc over each set and checks it
  policy.lua, templates/  structure checks, page template, style and script
site/                     the built website (generated, not committed)
```

Each set is ordinary Markdown with [pandoc citations](https://pandoc.org/MANUAL.html#citation-syntax) (`[@key]`). The build turns each set into one self-contained web page: no server, no external scripts or fonts, and it works offline. Concerns become cards with a dropdown of responses. Citations link to a reference list with DOIs. Your choices are saved in your own browser and nowhere else.

On every push to `main`, GitHub Actions builds every set and publishes `site/` to GitHub Pages. Problems such as a citation that isn't in the bibliography or a heading without an id don't stop the site from being published. They are reported as warnings on the commit or pull request, and listed on the run's summary page. Pull requests get the same checks.

### Links for workshops

A set's page takes options after `#` in its address, so a link or QR code can set up a session:

| Option | Effect |
|---|---|
| `view=<name>` | show only the concerns in a named view from the set's front matter, e.g. a short workshop version |
| `ws=<code>` | show a workshop code on the page and in the copied summary; choices are kept separately per code |

For example: `https://mo-seph.github.io/genai-policy/<set>/#view=short&ws=DLFT-0312`

## Previewing before you push

You need Python 3 and [pandoc](https://pandoc.org/installing.html) (version in [tools/README.md](tools/README.md)).

```bash
python3 tools/build.py --open                         # build every set and open the site
python3 tools/build.py policy-sets/my-set --open      # just one set, while editing it
```

What you see is exactly what will be published. The pages are self-contained files, so no web server is needed. Warnings are printed in the terminal.

## More detail

- [CONTRIBUTING.md](CONTRIBUTING.md): how to suggest changes, edit a set or add a new one
- [policy-sets/README.md](policy-sets/README.md): the policy-set format in full
- [tools/README.md](tools/README.md): how the build works and what it checks
- [CONTRIB-CLAUDE.md](CONTRIB-CLAUDE.md): instructions for AI coding agents working on this repository
