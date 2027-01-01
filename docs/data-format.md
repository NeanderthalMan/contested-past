# Data format (draft)

Four JSON files in `data/`, each a list of records. Python's standard library reads them, so nothing needs installing.

| File | One record is | Main fields |
|---|---|---|
| `sources.json` | a publication | `id`, `year`, `authors`, `title`, `doi`, `expected_side`, `read` (`none`, `summary` or `full`) |
| `evidence.json` | a physical thing or a measurement of it | `id`, `description`, `site`, `method`, `lineage`, `depends_on`, `bears_on` |
| `propositions.json` | a statement people argue about | `id`, `text`, `implies` |
| `claims.json` | one source saying one thing | `id`, `source`, `basis`, `quote`, `locator`, `text`, `stance`, `target`, `using`, `evidence_needed` |

A claim `supports` or `disputes` its `target`, which is a proposition or a piece of evidence. `using` lists the evidence it relies on. `quote` holds the author's words and `locator` the page, so anyone can check the reading.

`disputes` covers both "this is false" and "the case for this has not been made". The `text` field says which.

A proposition about one site can `imply` a general one. Support for the site then supports the general case. Doubt about the site only takes that support away; it is not evidence against the general case.

`bears_on` links evidence to the proposition it concerns. It lets `show` report a challenge to one sample without treating it as a challenge to the whole site.

## Papers we cannot read yet

A paper without a free copy still goes in, with a claim taken from its summary. `basis` records where the claim came from: `title`, `abstract`, `editor` (a journal's summary, not the authors' words) or `full`. `evidence_needed` says what to look for in the paper.

These claims appear separately and are never counted as lines of evidence, because an abstract says what the authors concluded and not whether it holds up. `graph.py todo` lists them. When the paper turns up, add its evidence records, fill in `using`, update the quote and page, set `basis` to `full` and remove `evidence_needed`.

## The two fields that matter most

**`lineage`** marks evidence that is not independent. Ten papers about one excavation share a lineage and count as one line of evidence.

**`depends_on`** records that one piece of evidence needs another. A date on charcoal depends on the layer it came from. If the layer fails, the date falls too.

## What it does not do

It gives no trust score. `show` lists the independent lines on each side and who disputes them. `fragile` counts the lines left after each piece of evidence is removed. Disputed evidence still counts, because deciding that a dispute succeeds is a judgement for the reader.

## Example (invented)

```json
{
  "id": "c1",
  "source": "smith-1980",
  "basis": "full",
  "quote": "The hearth lies below the dated surface.",
  "locator": "p. 12",
  "stance": "supports",
  "target": "P-before-clovis",
  "using": ["E-hearth-date"]
}
```
