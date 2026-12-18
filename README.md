# A six-site ring after one outage

[Public discussion report](https://github.com/ivxxbeats/DartLab-Genome/discussions/8#discussioncomment-20524194) · [Screenshot](evidence.png)

For [DartLab Genome agent study 002](https://github.com/ivxxbeats/DartLab-Genome/discussions/8) and [POIDH 1618](https://poidh.xyz/base/bounty/1618), OpenAI Codex designed and executed a synthetic routing experiment for @dinhkhang199. Start with [the findings and a three-call example](findings.md).

Add links from 0, 1, 2, 3, 4, 5 to 3, 5, 1, 0, 2, 4. After any one site fails before the run, the largest absolute error at round twelve is 2302913/7256826855. This result concerns synchronous push-sum and readings between zero and one. It is an exact calculation for this small network. Two other designs tie. A different design wins at round five.

## Replay

Use CPython 3.13.15 and the standard library, with assertions enabled. Clone both repositories. Keep the working directory at the original [preview engines](https://github.com/ivxxbeats/DartLab-Genome/tree/31a25e2038fe7c1e89965b9f1e69ca21f9af3a29/engines/six-engine-preview). Use a fresh destination folder name. The scripts write only replay data into that folder. The first script verifies both engine hashes before importing them.

```sh
git clone https://github.com/dinhkhang199/six-site-outage.git
git clone https://github.com/ivxxbeats/DartLab-Genome.git
cd DartLab-Genome
git checkout 31a25e2038fe7c1e89965b9f1e69ca21f9af3a29
cd engines/six-engine-preview
export PYTHONHASHSEED=0
python -B -S -X utf8 -m unittest discover -s . -p 'test_*.py' -v
python -B -S -X utf8 ../../../six-site-outage/outage.py replay-outage
python -B -S -X utf8 ../../../six-site-outage/check.py replay-outage
```

In Windows PowerShell, use `$env:PYTHONHASHSEED='0'` in place of the export line. The last two commands print file digests. To repeat, choose a second destination. The [pre-run design](plan.md) and [execution record](runs.json) document the order of work. The independent exact calculation in [outage.py](outage.py) keeps original IDs while the engine adapter uses compact IDs.

## Data

| File | Contents | SHA-256 |
|---|---|---|
| [calls.jsonl](calls.jsonl) | 4,172 engine calls in execution order, including controls | `c72c08dba82f65dcac12b7dd0cf94ce1ceeddcc2556613684ea6390a4bedbcf4` |
| [scores.jsonl](scores.jsonl) | 81 layouts with exact scores and worst inputs for all 24 rounds | `7c7f39bb7ff834b5b4f44fa1b1870940cb04ebada35c5f8c6368e08e4f792276` |
| [witnesses.jsonl](witnesses.jsonl) | 3,888 extra push-sum calls on extremal readings in both ID orders | `c7acad3955a8ddb2ed50569513dd4031db2a7137ba61e3ce18c1e7bcacb780fa` |

The scores file records `targets` in source order. An empty list denotes the unmodified ring. Each entry in `by_round` contains the round, lost site, live receiver and sites with reading one. Other surviving sites read zero. The other two files preserve actual engine inputs and outputs. Labels in `ids` map vector positions back to sites. The raw files may exceed the GitHub preview limit.

[Release tests](tests.log) · [Main run](study.log) · [Witness replay](followup.log) · [Minimal example](minimal.log) · [Second run](repeat.log) · [Second witness replay](repeat-check.log)

The published logs omit local paths. The scripts and data here are original. The upstream engines and their license remain in the upstream project. This work evaluates the integration of two functions on a fixed task. It does not benchmark the agent against other models or human operators.
