"""Runner to compare solvers on problems.
Usage: python runner.py knapsack --items path --capacity 50
       python runner.py tsp
"""
import argparse
import os
import json
from co_framework.solvers.greedy import KnapsackGreedy, TSPGreedyNearest
from co_framework.solvers.dp_memo import KnapsackDP, TSPHeldKarp
from co_framework.solvers.branch_and_bound import KnapsackBnB, TSPBnB
from problems import knapsack, tsp

HERE = os.path.dirname(__file__)
DEFAULT_ITEMS = os.path.join(HERE, 'combinatorial optimization problem', 'items.json')

parser = argparse.ArgumentParser()
parser.add_argument('problem', choices=['knapsack','tsp'])
parser.add_argument('--items', help='path to items.json (for knapsack)')
parser.add_argument('--capacity', type=int, default=50)
parser.add_argument('--tsp-n', type=int, default=8)
args = parser.parse_args()

if args.problem == 'knapsack':
    items_path = args.items or DEFAULT_ITEMS
    if not os.path.exists(items_path):
        print('items file not found, generating random instance')
        items = knapsack.generate_random(20)
    else:
        items = knapsack.load_items_from_file(items_path)
    capacity = args.capacity
    print(f"Running knapsack with {len(items)} items, capacity={capacity}\n")
    solvers = [KnapsackGreedy(), KnapsackDP(), KnapsackBnB()]
    results = []
    for s in solvers:
        res = s.solve(items, capacity)
        results.append(res)
        print(f"{res.name}: value={res.value}, time={res.time_ms:.3f}ms, meta={res.meta}")

elif args.problem == 'tsp':
    pts = tsp.sample_points_circle(args.tsp_n)
    d = tsp.euclidean_distance_matrix(pts)
    print(f"Running TSP with n={len(pts)}\n")
    solvers = [TSPGreedyNearest(), TSPHeldKarp(), TSPBnB()]
    for s in solvers:
        # TSPHeldKarp returns cost only for now
        try:
            res = s.solve(d)
        except TypeError:
            res = s.solve(d)
        print(f"{res.name}: cost={res.value}, time={res.time_ms:.3f}ms")
