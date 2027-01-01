# clovis-graph

A graph of who claimed what, on what evidence, in the debate over whether Clovis people were the first in the Americas.

It asks three questions:

1. Using only work from before 1997, did Clovis First already look weak?
2. Were earlier sites rejected for flaws that were tolerated at Clovis sites?
3. Which single piece of evidence, if removed, changes the conclusion most?

No claims have been extracted yet. The design is a draft: [data format](docs/data-format.md), [selection rules](docs/selection-rules.md), [reading list](docs/reading-list.md).

```sh
python3 graph.py check
python3 graph.py show P-before-clovis --as-of 1996
python3 graph.py fragile P-before-clovis
python3 tests/test_graph.py
```
