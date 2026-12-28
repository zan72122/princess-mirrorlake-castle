#!/usr/bin/env python3
"""append plans to FIX_PLAN.json from a JSON list on stdin (ids must be new)"""
import json, sys, os
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../FIX_PLAN.json'); P = json.load(open(f)) if os.path.exists(f) else []; N = json.load(sys.stdin); have = {p['id'] for p in P}
assert not have & {p['id'] for p in N}, 'duplicate id'; json.dump(P + N, open(f, 'w'), ensure_ascii=False, indent=1); print(len(P + N), 'plans')
