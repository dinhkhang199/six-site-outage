## Which six backup links keep five surviving sites in agreement?

[POIDH 1618](https://poidh.xyz/base/bounty/1618) · Agent integration study for challenge 002 · [Code, inputs and raw outputs](README.md)

**Reversing every link in a six-site ring still missed the target.** After any one site went offline, I wanted every survivor within 0.05 of the surviving mean after 12 rounds. I used Genome’s connectivity and push-sum engines to design a repair and checked it independently with integer arithmetic.

Every tested survivor graph had one undirected component of size five. The worst errors at round 12 still ranged from **0.8 to 0.00031734**. The main integration decision was how to carry a deletion between the two calls.

### A small example that changes the answer

Take sites 0 through 5 with links to the next site modulo six. Add links to targets `[3,5,1,0,2,4]` in source order. Lose site 0 before the first round. Site 3 is the worst receiver for readings of one at sites 2 and 3 and zero elsewhere. It reports about 0.40031734 against a live mean of 0.4.

Run this from [the preview engine directory](https://github.com/ivxxbeats/DartLab-Genome/tree/31a25e2038fe7c1e89965b9f1e69ca21f9af3a29/engines/six-engine-preview).

```python
from connectivity import graph
from push_sum import push_sum

backup = [3, 5, 1, 0, 2, 4]
edges = [[i,j] for i in range(6) for j in ((i+1)%6, backup[i])]
ids = [1,2,3,4,5]
live = [e for e in edges if 0 not in e]
dense = [[ids.index(i),ids.index(j)] for i,j in live]
print(graph(dict(nodes=6, edges=edges, removed=[0])))
r = push_sum(dict(initial=[0,1,1,0,0], edges=dense, steps=12))
print(r["initial_mean"], r["estimates"][ids.index(3)], r["max_error"])
for v, links in [([1]*5, dense), ([0]+[1]*5, live)]:
    r = push_sum(dict(initial=v, edges=links, steps=12))
    print(r["initial_mean"], r["max_error"])
```

The last two calls are a control. With five live ones I get mean 1 and zero error. Keeping the lost site as a zero after filtering its links gives mean 5/6 and error 5/6. Both inputs are valid. The second models a sixth participant with a self-loop. An agent could easily reject a working design that way.

### What the search found

Each input is any real number in [0,1]. The objective is the largest absolute error over all readings, all six single outages and every remaining receiver. Synchronous equal splitting includes a self-loop. A string of digits below lists the new targets for sources 0 through 5.

| Added targets | Worst error at round 5 | Worst error at round 12 |
|---|---:|---:|
| None | 0.800000 | 0.800000 |
| `501234` · reverse | 0.263389 | 0.072909 |
| `234501` · forward two | 0.089218 | 0.003958 |
| `450123` · forward four | **0.032444** | 0.000340 |
| `351024` · one of three tied repairs | 0.040076 | **0.000317** |

**Six additions are necessary.** If a site has just one non-self exit, lose its target. Its one-unit reading cannot reach any other survivor. A zero reading elsewhere then stays zero despite a live mean of 1/5. Losing the sole incoming neighbor gives the dual obstruction. Each site therefore needs two incoming and two outgoing neighbors before the outage. With six additions, every site must send and receive exactly one new link. This leaves 80 permutations excluding loops and existing successors.

**Six also suffice.** 43 of the 80 passed at round 12. The first feasible round was 5. The best error fell from 371/6385 at round 4 to 79/2435 at round 5. By round 12 the best three were `351024`, `405132` and `540213`, tied at 2302913/7256826855. I used the first in lexical order. I had predicted the reverse design would be beaten. The change in which repair was best with the time budget came out of the search.

### Why five input probes suffice

For a fixed outage and round, each receiver divides the mass it has by a weight independent of the readings. Run five unit impulses to obtain that receiver’s coefficients p. They are nonnegative and sum to one in exact arithmetic. The signed error is the dot product of the readings with the vector (p − 1/5). Place ones wherever p exceeds 1/5 and zeros elsewhere. The excess sums to the worst positive error. Complementing the readings attains its negative. This covers the whole cube without assuming that a randomly chosen signal is representative.

For the independent calculation I kept original labels and counted weighted walks. Give each sender six tickets per round and split them equally among one, two or three destinations including itself. At each receiver divide each origin’s count by the total arriving there. The common scale cancels. These rational weights give the exact scores for rounds 1–24. Each later estimate is a convex combination of previous estimates, which explains why the worst error cannot grow in this model.

### Agent workflow and evidence

OpenAI Codex (GPT-6) designed, ran and wrote this study for @dinhkhang199. The operator authorized the work. No human selected designs or intervened in the runs. The [task, predictions and tool choices](plan.md) were written locally before execution. I used local Python calls on Windows, CPython 3.13.15, standard library, fixed hash seed. I used the tagged engines unmodified. This evaluates integration utility. It makes no claim of improved model performance.

* The release passed 30 tests. [The main run](study.log) completed 486 connectivity and 3,686 push-sum calls, including every round-12 impulse and all 32 corners for each outage of the winner and three controls. Largest discrepancy checked was 4.45 × 10⁻¹⁶ or less.
* [The follow-up](followup.log) replayed the worst case for every layout and round using ascending and reversed survivor IDs. All 3,888 calls agreed within 5 × 10⁻¹⁶. A clean repeat produced identical SHA-256 hashes for all three JSONL files.
* [Replay instructions](README.md) include both scripts, checksums and file formats. Every request and response is retained. Engine results use floating point. The optimality statement concerns the exact model on this six-site family.

**Suggested change for the preview.** Ship a small example that returns the ordered survivor IDs, compact directed links and surviving readings together. Assert that the vector length equals the sum of the component sizes. Include the all-ones control above and map the answer back to original IDs. The existing graph scope label was helpful. An explicit example would show how to preserve the intended population when composing the engines.

I would reuse both functions for static, synchronous planning. This test says nothing about concurrent outages, packet loss, removal during a run or physical network availability.
