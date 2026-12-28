#!/usr/bin/env python3
"""How each fix was judged at every re-measurement, read from the committed versions of FIX_PLAN.json. usage: plan_history.py > history.md
A fix is marked done by the person who made it before it is measured, so every verdict other than 直った is a case of 'thought fixed, but the number had not moved'."""
import json, subprocess, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); g = lambda *a: subprocess.run(['git', '-C', R, *a], capture_output=True, text=True).stdout
S = {'直った': '直', '一部だけ動いた': '一部', '未検証の修正（動かなかった）': '×', '目視だけで確かめた（指標なし）': '目視'}; T = {}; seen = {}
V = [json.loads(g('show', f'{h}:FIX_PLAN.json')) for h in reversed(g('log', '--format=%h', '--', 'FIX_PLAN.json').split())] + [json.load(open(f'{R}/FIX_PLAN.json'))]
for P in V:
    for p in P:
        T.setdefault(p['id'], []); k = json.dumps(p.get('result'))
        if p.get('done') and p.get('verdict') and p.get('result') is not None and seen.get(p['id']) != k: seen[p['id']] = k; T[p['id']].append(S[p['verdict']])
P = V[-1]; M = [p for p in P if p['targets'] and p.get('done')]; last = {p['id']: S.get(p.get('verdict'), '—') for p in P}; late = [p['id'] for p in P if '登録は直しの後' in p.get('note', '') or '登録より前' in p.get('note', '') or '事前登録なし' in p.get('note', '')]
print(f"- 修正計画の総数：{len(P)}件（うち直さないと決めたもの {sum(bool(p.get('skip')) for p in P)}件）"); print(f"- 対象領域と対象指標を決めた件数：{len([p for p in P if p['targets']])}件。目視だけの項目：{len([p for p in P if not p['targets']])}件"); print(f"- 登録より先にコードを入れてしまった件数：{len(late)}件（{'、'.join(late)}）")
for k, n in (('直', '再測定で動きを確認できた（直った）'), ('一部', '一部の指標だけ動いた'), ('×', '最後まで動かなかった（未検証の修正）')): L = [p['id'] for p in M if last[p['id']] == k]; print(f"- {n}：{len(L)}件（{'、'.join(L)}）")
F = [i for i, t in T.items() if any(x in '×一部' for x in t)]; print(f"- 「直ったつもりが動いていなかった」ことが一度でもあった件数：{len(F)}件（{'、'.join(F)}）"); B = [i for i in F if last[i] == '直']; print(f"- そのうち、やり直して最後に動いた件数：{len(B)}件（{'、'.join(B)}）"); W = [i for i, t in T.items() if any(a == '直' and b != '直' for a, b in zip(t, t[1:]))]; print(f"- いったん「直った」のに、あとの修正で戻った件数：{len(W)}件（{'、'.join(W)}）\n")
print('| 修正 | 重大さ | 出どころ | 再測定ごとの判定 |\n|---|---|---|---|'); [print(f"| {p['id']} {p['issue'][:34]}{'…' if len(p['issue']) > 34 else ''} | {p['sev']} | {p['from'][:16]} | {' → '.join(T[p['id']]) or '—'} |") for p in P]
from collections import Counter, defaultdict
src = lambda p: '監査（別エージェント）' if p['from'].startswith('監査') else '実装者の目視・自己点検'
print('\n出どころ：' + '、'.join(f'{k} {n}件' for k, n in Counter(map(src, P)).items()) + '。画像の測定値が最初に見つけたもの 0件（FX64 は遊びの通し試験、FX78 は形の検査の残りの値から見つけた）')
C = defaultdict(lambda: [0, 0, set()])
for p in P:
    for t, r in zip(p['targets'], p.get('result') or []): k = '形・動作の検査（geocheck.py、runcheck.mjs）' if t[0] in ('geo', 'run') else t[2]; C[k][0 if r[2] else 1] += 1; C[k][2].add(p['id']) if not r[2] else 0
print('\n| 指標 | 動いた | 動かなかった | 動かなかった修正 |\n|---|---|---|---|'); [print(f"| {k} | {a} | {b} | {'、'.join(sorted(q)) or '—'} |") for k, (a, b, q) in sorted(C.items(), key=lambda x: -sum(x[1][:2]))]
a, b = (sum(v[i] for k, v in C.items() if not k.startswith('形')) for i in (0, 1)); print(f'\n画像の指標だけの合計：{a + b}個のうち、動いた {a}、動かなかった {b}')
