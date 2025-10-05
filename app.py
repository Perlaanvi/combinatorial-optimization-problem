from flask import Flask, render_template, request, redirect, url_for, jsonify
import os
import json
import time
from io import TextIOWrapper
import sys

# The repository layout has `templates/` and `static/` in the project root,
# while this `app.py` is inside a nested folder. Make Flask look in the
# parent folder for templates and static so render_template can find files.
base_dir = os.path.normpath(os.path.join(os.path.abspath(os.path.dirname(__file__)), '..'))
templates_dir = os.path.join(base_dir, 'templates')
static_dir = os.path.join(base_dir, 'static')
# Make sure the project root (base_dir) is on sys.path so `co_framework` can be imported
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)
app = Flask(__name__, template_folder=templates_dir, static_folder=static_dir)

# Now safe to import framework solvers
from co_framework.solvers.branch_and_bound import KnapsackBnB

# ---------- Algorithms ----------

def knapsack_greedy(items, capacity):
    """
    Greedy heuristic: sort by value/weight ratio, pick until capacity.
    Returns selected items, total_value, total_weight.
    Note: not optimal for 0/1 knapsack in general.
    """
    # compute ratio and sort descending
    items_sorted = sorted(items, key=lambda it: (it['value'] / it['weight']) if it['weight']>0 else float('inf'), reverse=True)
    total_weight = 0
    total_value = 0
    selected = []
    for it in items_sorted:
        if total_weight + it['weight'] <= capacity:
            selected.append(it)
            total_weight += it['weight']
            total_value += it['value']
    return selected, total_value, total_weight

def knapsack_dp(items, capacity):
    """
    Classic 0/1 Knapsack dynamic programming (iterative).
    Returns selected items, max_value, total_weight.
    Works for integer weights.
    """
    n = len(items)
    # Create DP table (n+1) x (capacity+1)
    # dp[i][w] = max value using first i items with capacity w
    dp = [[0]*(capacity+1) for _ in range(n+1)]
    for i in range(1, n+1):
        val = items[i-1]['value']
        wt = items[i-1]['weight']
        for w in range(capacity+1):
            if wt <= w:
                dp[i][w] = max(dp[i-1][w], dp[i-1][w-wt] + val)
            else:
                dp[i][w] = dp[i-1][w]
    # reconstruct selected items
    w = capacity
    selected = []
    total_weight = 0
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i-1][w]:
            it = items[i-1]
            selected.append(it)
            w -= it['weight']
            total_weight += it['weight']
    selected.reverse()
    return selected, dp[n][capacity], total_weight

# ---------- Helpers ----------

def parse_items_from_form(form):
    """
    Expect items entered as rows: name, weight (int), value (int)
    Or parse a JSON textarea if provided.
    """
    items = []
    # check for JSON textarea
    json_text = form.get('json_items', '').strip()
    if json_text:
        try:
            parsed = json.loads(json_text)
            if isinstance(parsed, list):
                for it in parsed:
                    items.append({
                        'name': it.get('name', 'item'),
                        'weight': int(it['weight']),
                        'value': int(it['value'])
                    })
                return items
        except Exception:
            # fallthrough to individual form rows
            pass

    # parse rows up to some limit
    i = 0
    while True:
        prefix = f'it_name_{i}'
        if prefix not in form:
            break
        name = form.get(f'it_name_{i}', '').strip()
        weight = form.get(f'it_weight_{i}', '').strip()
        value = form.get(f'it_value_{i}', '').strip()
        try:
            weight_i = int(weight)
            value_i = int(value)
            if name == '':
                name = f'item_{i+1}'
            items.append({'name': name, 'weight': weight_i, 'value': value_i})
        except:
            pass
        i += 1
    return items

# ---------- Routes ----------

@app.route('/', methods=['GET'])
def index():
    # Load sample items.json if present
    sample = []
    # try to load items.json located alongside this app.py
    try:
        here = os.path.dirname(__file__)
        sample_path = os.path.join(here, 'items.json')
        if os.path.exists(sample_path):
            with open(sample_path, 'r', encoding='utf-8') as f:
                sample = json.load(f)
        else:
            # fallback to project root
            with open('items.json', 'r', encoding='utf-8') as f:
                sample = json.load(f)
    except Exception:
        sample = []
    return render_template('index.html', sample_items=sample)

@app.route('/solve', methods=['POST'])
def solve():
    # capacity comes from form
    try:
        capacity = int(request.form.get('capacity', '0'))
    except:
        capacity = 0
    # parse items
    items = []
    # file upload
    file = request.files.get('items_file')
    if file and file.filename:
        try:
            data = json.load(TextIOWrapper(file.stream, encoding='utf-8'))
            if isinstance(data, list):
                for it in data:
                    items.append({'name': it.get('name','item'), 'weight': int(it['weight']), 'value': int(it['value'])})
        except Exception as e:
            # fallback to form parse
            items = parse_items_from_form(request.form)
    else:
        items = parse_items_from_form(request.form)

    # Validate
    if not items or capacity <= 0:
        return redirect(url_for('index'))

    # Run Greedy
    t0 = time.perf_counter()
    greedy_sel, greedy_value, greedy_weight = knapsack_greedy(items, capacity)
    t1 = time.perf_counter()
    greedy_time_ms = (t1 - t0)*1000

    # Run DP
    # For DP, ensure weights are integers and capacity is reasonable
    t0 = time.perf_counter()
    dp_sel, dp_value, dp_weight = knapsack_dp(items, capacity)
    t1 = time.perf_counter()
    dp_time_ms = (t1 - t0)*1000

    # Run Branch & Bound (from framework)
    try:
        bnb_solver = KnapsackBnB()
        t0 = time.perf_counter()
        bnb_res = bnb_solver.solve(items, capacity)
        t1 = time.perf_counter()
        # bnb_res is a Result object from the framework
        bnb_time_ms = (t1 - t0)*1000
        bnb_selected = bnb_res.solution if hasattr(bnb_res, 'solution') else None
        bnb_value = bnb_res.value if hasattr(bnb_res, 'value') else None
        bnb_weight = None
        try:
            if bnb_selected:
                bnb_weight = sum(int(it.get('weight', 0)) for it in bnb_selected)
        except Exception:
            bnb_weight = None
    except Exception:
        bnb_selected = None
        bnb_value = None
        bnb_weight = None
        bnb_time_ms = 0

    # Prepare results summary
    result = {
        'capacity': capacity,
        'items_count': len(items),
        'greedy': {
            'selected': greedy_sel,
            'value': greedy_value,
            'weight': greedy_weight,
            'time_ms': round(greedy_time_ms, 3)
        },
        'dp': {
            'selected': dp_sel,
            'value': dp_value,
            'weight': dp_weight,
            'time_ms': round(dp_time_ms, 3)
        }
    }
    # attach bnb
    result['bnb'] = {
        'selected': bnb_selected,
        'value': bnb_value,
        'weight': bnb_weight,
        'time_ms': round(bnb_time_ms, 3)
    }
    return render_template('index.html', result=result, sample_items=items)

if __name__ == '__main__':
    app.run(debug=True)

