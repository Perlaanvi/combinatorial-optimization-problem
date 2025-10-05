Combinatorial optimization mini-framework

This project provides a tiny framework and example solvers for combinatorial optimization problems.

Implemented problems:
- Knapsack (0/1)
- TSP (small instances)

Implemented solver approaches (3 for each problem):
- Greedy (fast heuristic)
- Dynamic Programming / Memoization (exact when applicable)
- Branch & Bound / Backtracking (exact with pruning)

How to run

From project root (PowerShell):

python runner.py knapsack --items "combinatorial optimization problem\items.json" --capacity 50

python runner.py tsp --tsp-n 8

You can also generate random knapsack instances by omitting --items.

Notes
- DP / Held-Karp are exponential and only suitable for small instances.
- Branch & Bound uses simple bounding heuristics and may still be slow on larger inputs.

