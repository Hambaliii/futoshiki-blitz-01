# Queue-Propagated Futoshiki Blitz

[![Make Fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![Rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Hambaliii/futoshiki-blitz-01/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![Reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Hambaliii/futoshiki-blitz-01/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A fast Futoshiki solver built for the make.fun bounty: given up to 32 inequality-grid puzzles (4×4 to 8×8, each with a unique solution), it finds the completed grid for every puzzle as quickly as possible in pure Python 3.13 standard library, reading the single `*.in` file from the input directory and writing the matching `.out` file (falling back to stdin/stdout when no input file is present).

Bounty page: https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989

## Algorithm

- **Bitmask domains:** each cell's candidates are a single integer bitmask; per-size structures (peers, units, unit masks, greater/less-than trim masks, popcount table) are precomputed once and cached across puzzles.
- **Queue propagation:** a work queue spreads singleton assignments to peers and trims domains through inequality edges using precomputed mask tables, tracking dirty row/column units as an integer bitmask.
- **Bit-parallel unit inference:** each dirty unit is processed with once/twice bit accumulation to find hidden singles in one pass, followed by naked-pair elimination and (near the root) naked-triple elimination.
- **Weighted-ratio branching:** activity weights on units and inequality edges grow whenever they produce a contradiction; search branches on the cell minimizing candidates-per-weight, or on a (unit, value) pair when a value has fewer placements than the best cell has candidates (counted bit-parallel per unit).
- **Probe-ordered values:** candidate values are tried in order of increasing total domain size after a trial fixpoint, so the most constraining value goes first.
