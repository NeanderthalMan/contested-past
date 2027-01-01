# On What Evidence

Who claimed what, and why they thought so. Website: https://neanderthalman.github.io/on-what-evidence/

There are two topics: whether Clovis people were the first in the Americas, and whether cold fusion (LENR) deserved to be dismissed. The Clovis topic asks three questions:

1. Using only work from before 1997, did Clovis First already look weak?
2. Were earlier sites rejected for flaws that were tolerated at Clovis sites?
3. Which single piece of evidence, if removed, changes the conclusion most?

Many claims still come from abstracts, with the evidence behind them to be filled in. In the Clovis topic, Paisley Caves, White Sands and Monte Verde have evidence from full texts. None of the three questions can be answered yet. Details: [data format](docs/data-format.md), [selection rules](docs/selection-rules.md), [reading list](docs/reading-list.md).

```sh
python3 graph.py check
python3 graph.py show P-before-clovis --as-of 1996
python3 graph.py fragile P-before-clovis
python3 graph.py todo
python3 build_site.py        # writes the website to _site/
python3 -m unittest discover tests
```

To challenge a claim or add evidence, see [CONTRIBUTING.md](CONTRIBUTING.md). The website is published only when someone runs the "Publish site" workflow by hand.

## Licence

Code: [MIT](LICENSE). Data in `data/`: [CC BY 4.0](data/LICENSE.md), except quotations, which belong to their authors and publishers.
