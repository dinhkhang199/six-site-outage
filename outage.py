"""Run from the DartLab six-engine-preview directory. Output goes to a fresh folder."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import permutations, product
from pathlib import Path
import json
import sys

assert __debug__
root = Path.cwd()
dest = Path(sys.argv[1])
dest.mkdir()
for name, checksum in [
    ("connectivity.py", "3d5ed7aa6b630c657829f6d65555d081b695b74b577cfe8e554ccf0bd48e93ef"),
    ("push_sum.py", "1db48f98867196b4a06b88eddbe13304253e36007993b9267b3d4257e3f9b3f0")
]:
    assert sha256((root / name).read_bytes()).hexdigest() == checksum
sys.path.insert(0, str(root))
from connectivity import graph
from push_sum import push_sum

sites = range(6)
ring = [[i, (i+1)%6] for i in sites]
reverse = tuple((i-1)%6 for i in sites)
skip = tuple((i+2)%6 for i in sites)
plans = [p for p in permutations(sites) if all(p[i] not in ring[i] for i in sites)]
calls = Counter()
largest_delta = 0.
trace = (dest / 'calls.jsonl').open('xb')

def log(file, obj):
    file.write((json.dumps(obj, sort_keys=True, separators=(',',':'), allow_nan=False)+'\n').encode())

def call(fn, data):
    event = dict(engine=fn.__module__, request=data)
    calls[event['engine']] += 1
    try:
        event['response'] = fn(data)
    except Exception as exc:
        event['error'] = repr(exc)
        raise
    finally:
        log(trace, event)
    return event['response']

def compare(a, b):
    global largest_delta
    diff = abs(a - float(b))
    largest_delta = max(largest_delta, diff)
    assert diff <= 1e-12, (a, b)

def survivors(p, lost):
    edges = ring + [[i, v] for i, v in enumerate(p)]
    ids = [i for i in sites if i != lost]
    dense = [[ids.index(i), ids.index(j)] for i, j in edges if lost not in (i,j)]
    return edges, ids, dense

def walk(edges, ids):
    # Integer paths indexed by original site labels. A path holds one ticket at t=0.
    # Scatter is not used here. Pull each cell from its incoming predecessor list.
    links = {(i,j) for i,j in edges if i in ids and j in ids} | {(i,i) for i in ids}
    incoming = {j:[(i, 6//sum(x==i for x,y in links)) for i in ids if (i,j) in links] for j in ids}
    counts = {(j,k):int(j == k) for j in ids for k in ids}
    for t in range(1,25):
        counts = {(j,k):sum(n*counts[i,k] for i,n in incoming[j]) for j in ids for k in ids}
        assert all(sum(counts[j,k] for j in ids)==6**t for k in ids)
        yield t, [[F(counts[j,k],sum(counts[j,x] for x in ids)) for k in ids] for j in ids]

def score(matrix):
    gaps = [sum(max(v-F(1,5),0) for v in row) for row in matrix]
    j = gaps.index(max(gaps))
    return gaps[j], j, [int(v>F(1,5)) for v in matrix[j]]

def PS(edges, v, t=12):
    return call(push_sum, dict(initial=v, steps=t, edges=edges))

def check_static(edges, lost, ids):
    r = call(graph, dict(nodes=6, edges=edges, removed=[lost]))
    reached = {ids[0]}
    for _ in ids:
        reached |= {v for e in edges if lost not in e and reached.intersection(e) for v in e}
    assert reached == set(ids) and r['component_sizes']==[5]
    compare(r['largest_component_fraction_original'], F(5,6))

def evaluate(p):
    global largest_delta
    worst = {}
    engine_scores = []
    for lost in sites:
        edges, ids, dense = survivors(p,lost)
        check_static(edges, lost, ids)
        for t, matrix in walk(edges, ids):
            gap, j, witness = score(matrix)
            if t not in worst or gap > worst[t][0]:
                worst[t] = gap, lost, ids[j], [v for v,x in zip(ids,witness) if x]
            if t != 12:
                continue
            impulses = [PS(dense, [int(i==k) for i in ids])['estimates'] for k in ids]
            for r, row in enumerate(matrix):
                for k, v in enumerate(row):
                    compare(impulses[k][r], v)
            estimate = max(sum(max(v-0.2,0) for v in row) for row in zip(*impulses))
            engine_scores.append(estimate)
            compare(estimate, gap)
            result = PS(dense, witness)
            compare(result['max_error'], gap)
            compare(result['estimates'][j]-sum(witness)/5, gap)
    assert all(worst[t][0] >= worst[t+1][0] for t in range(1,24))
    return worst, max(engine_scores)

records = {}
engine = {}
with (dest/'scores.jsonl').open('xb') as f:
    for p in [(), *plans]:
        records[p], engine[p] = evaluate(p)
        log(f, dict(targets=p, engine12=engine[p], by_round=[
            dict(t=t, gap=str(g), lost=l, receiver=r, ones=o)
            for t,(g,l,r,o) in records[p].items()]))

def best(t):
    return min(plans, key=lambda p: (records[p][t][0],p))

winner = best(12)
def tied(t):
    return [p for p in plans if records[p][t][0]==records[best(t)][t][0]]
assert set(tied(12))=={p for p in plans if abs(engine[p]-min(engine.values()))<1e-12}
print('Python',sys.version.split()[0], 'permutations',len(plans))
print('twelve-round ties',tied(12))
print('passes by round 12',sum(records[p][12][0]<=F(1,20) for p in plans))
first = next(t for t in range(1,25) if records[best(t)][t][0] <= F(1,20))
for t in sorted({first-1, first, 12, 24}):
    print('t, plan, error, witness', t,best(t),float(records[best(t)][t][0]),records[best(t)][t])
for p in dict.fromkeys([(), reverse, skip, winner]):
    gap, lost, receiver, ones = records[p][12]
    print('control or winner',p,float(gap),str(gap),lost,receiver,ones)
    corner = 0.
    for outage in sites:
        _, ids, dense = survivors(p,outage)
        for v in product([0,1], repeat=5):
            r = PS(dense,list(v))
            compare(r['max_error'],max(abs(x-sum(v)/5) for x in r['estimates']))
            corner = max(corner,r['max_error'])
    compare(corner,gap)

# Padding control on constant live values, deleting only incident links.
lost = 0
edges, ids, dense = survivors(winner,lost)
clean = PS(dense,[1]*5)
padded = PS([e for e in edges if lost not in e],[0,1,1,1,1,1])
compare(clean['max_error'],0)
compare(padded['max_error'],F(5,6))
print('clean and padded means/errors',clean['initial_mean'],clean['max_error'],
      padded['initial_mean'],padded['max_error'])
trace.close()
print('calls',dict(calls),'largest absolute discrepancy',largest_delta)
for name in ('calls.jsonl','scores.jsonl'):
    print(name,sha256((dest/name).read_bytes()).hexdigest())
