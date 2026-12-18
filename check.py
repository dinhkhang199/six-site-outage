"""Follow-up: validate every proposed extremum, and test relabeling."""
import hashlib, json, sys
from fractions import Fraction as F
from pathlib import Path
assert __debug__
sys.path.insert(0,str(Path.cwd()))
from push_sum import push_sum

files=Path(sys.argv[1])
scores=[json.loads(line) for line in (files/'scores.jsonl').read_text().splitlines()]
assert len({tuple(r['targets']) for r in scores})==len(scores)==81
count=0
err=0
with (files/'witnesses.jsonl').open('xb') as output:
    for row in scores:
        p=row['targets']
        links=[[i,(i+1)%6] for i in range(6)] + [list(e) for e in enumerate(p)]
        assert [w['t'] for w in row['by_round']]==list(range(1,25))
        for w in row['by_round']:
            lost=w['lost']
            active=[i for i in range(6) if i!=lost]
            for ids in (active,active[::-1]):
                remap={v:i for i,v in enumerate(ids)}
                body=dict(edges=[[remap[a],remap[b]] for a,b in links if a!=lost and b!=lost],
                          initial=[int(v in w['ones']) for v in ids],steps=w['t'])
                r=push_sum(body)
                expected=float(F(w['gap']))
                observed=r['estimates'][remap[w['receiver']]]-sum(body['initial'])/5
                err=max(err,abs(r['max_error']-expected),abs(observed-expected))
                assert err<1e-12
                rec=dict(targets=p,ids=ids,request=body,response=r)
                output.write((json.dumps(rec,sort_keys=True,separators=(',',':'))+'\n').encode())
                count+=1
print('witness calls',count,'max discrepancy',err)
print('witnesses.jsonl',hashlib.sha256((files/'witnesses.jsonl').read_bytes()).hexdigest())
