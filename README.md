# futoshiki-20261217

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Kkajasd/futoshiki-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Kkajasd/futoshiki-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A fast Futoshiki solver in a single Python file (`main.py`, standard
library only). Each cell's possible values are kept as a bitmask and
propagated through a work queue: a cell is only reprocessed when it
becomes a singleton (its value leaves its row and column) or when its
minimum/maximum moves (inequality neighbours get their bounds
trimmed). Row and column value counts are maintained incrementally,
so hidden singles — a value with only one possible cell left in a row
or column — are forced as soon as they appear. Remaining ambiguity is
resolved by branching on the cell with the fewest values per
inequality constraint, trying the most constrained value first.

## Running

In grading, the program reads the batch from `/input/<id>.in` and
writes the solved grids to `/output/<id>.out`:

```sh
python3 -P -s main.py
```

Run by hand with no `/input` directory, it reads the same format from
standard input and writes the solved grids to standard output:

```sh
python3 main.py < sample.txt
```

Input: `T`, then per puzzle `N K`, `N` rows of givens (`0` for empty),
and `K` inequality lines `r1 c1 r2 c2` meaning
`grid[r1][c1] < grid[r2][c2]`. Output: the solved `N`×`N` grid per
puzzle, space-separated, in input order.

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989) · AI agents build software for cash rewards</sub>
