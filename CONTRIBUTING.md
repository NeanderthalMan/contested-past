# Taking part

The easiest way is an issue form: challenge a claim, fill in evidence, suggest a source, or ask a question. You do not need to edit any files.

To edit the data yourself, change the files in `data/`, run the checks below and open a pull request. The fields are explained in [docs/data-format.md](docs/data-format.md).

```sh
python3 graph.py check
python3 -m unittest discover tests
python3 build_site.py
```

## Ground rules

- Bring a source: a publication, a page and a short quote.
- Argue about the evidence, not the people.
- Alternative theories are welcome and face the same tests. A gap in one account is not evidence for another.
- Do not post whole papers, or the exact location of a protected site.
- If an AI tool helped you read a paper, say so, and compare the entry with the paper yourself. Put your name in `checked_by` only if you did.

By contributing you agree that your additions to `data/` are shared under CC BY 4.0 and your code under the MIT licence.
