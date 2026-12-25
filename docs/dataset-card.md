---
license: cc-by-4.0
language:
  - en
pretty_name: lean-explore-bench
size_categories:
  - 1K<n<10K
task_categories:
  - text-retrieval
tags:
  - lean4
  - mathlib
  - theorem-proving
  - search
  - benchmark
configs:
  - config_name: queries
    default: true
    data_files:
      - split: test
        path: queries/test.jsonl
      - split: development
        path: queries/development.jsonl
  - config_name: runs
    data_files:
      - split: leanexplore
        path: runs/leanexplore.jsonl
      - split: leansearch
        path: runs/leansearch.jsonl
      - split: leanfinder
        path: runs/leanfinder.jsonl
      - split: octosearch
        path: runs/octosearch.jsonl
      - split: lumen
        path: runs/lumen.jsonl
      - split: bm25
        path: runs/bm25.jsonl
---

# LeanExplore Bench

A benchmark for search engines that find Lean 4 declarations in Mathlib: 3,200
queries, each with one or more graded answers.

Code and scoring: <https://github.com/lean-explore/lean-explore-bench>

## Contents

| Bucket | Queries | Forms |
| --- | ---: | --- |
| Names and keywords | 800 | `name`, `names`, `names+keywords`, `keywords` |
| Natural language | 800 | `prose`, `prose+names` |
| Formal | 800 | `formal` (statements and patterns), `goal` (proof states) |
| Real questions | 800 | `question`, derived from Lean Zulip threads |

There are 2,560 test queries and 640 development queries, a fifth of each bucket.
Tune only on the development split.

## Fields

The dataset has two configurations, `queries` and `runs`. `queries` has one row per
query, in a `test` and a `development` split.

| Field | Content |
| --- | --- |
| `id` | Stable identifier. |
| `query` | The text sent to a search engine. |
| `bucket`, `form` | The bucket and form from the table above. |
| `split` | `test` or `development`. |
| `answers` | List of `{name, grade}`, best first. `name` is a Mathlib declaration. |

A grade of 3 answers the query directly, 2 is usable after a clear adaptation, and
1 is related but not enough.

`runs` has one split per engine and one row per query: `id` and `documents`, the
ten declarations the engine returned, best first.

## Scoring

A result is a hit when it is an answer graded 2 or 3. A query scores 1/n, where n
is the position of the first hit in the first ten results, and 0 if there is none
(MRR@10). The benchmark score is the mean of the four bucket scores. The `leb score`
command in the repository computes it.

A correct result that is not labelled counts as a miss, so have a new engine's
results graded before comparing its score with the ones below.

## Results

MRR@10 on the test split, with the share of queries whose first result is a hit in
brackets.

| Bucket | Lumen | Lean Finder | LeanSearch | Octo Search | LeanExplore | BM25 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Names and keywords | 0.94 (0.91) | 0.83 (0.76) | 0.75 (0.63) | 0.70 (0.58) | 0.67 (0.52) | 0.43 (0.31) |
| Natural language | 0.97 (0.96) | 0.93 (0.88) | 0.82 (0.72) | 0.75 (0.64) | 0.63 (0.48) | 0.22 (0.13) |
| Formal | 0.97 (0.96) | 0.92 (0.89) | 0.80 (0.69) | 0.71 (0.59) | 0.28 (0.15) | 0.46 (0.30) |
| Real questions | 0.81 (0.76) | 0.66 (0.58) | 0.58 (0.47) | 0.52 (0.42) | 0.36 (0.27) | 0.15 (0.11) |
| **Benchmark score** | **0.93 (0.90)** | **0.83 (0.78)** | **0.74 (0.63)** | **0.67 (0.56)** | **0.48 (0.36)** | **0.31 (0.21)** |

Lumen is the development version of LeanExplore and is not yet released; the
LeanExplore column is the current hosted service. LeanExplore, LeanSearch, and Lean
Finder were queried from 11 to 13 November 2026 and Octo Search on 28 November
2026, each with its default settings. BM25 is a
keyword baseline whose results were not graded for extra answers, so its scores are
lower bounds.

## How it was made

- **Written queries (2,400).** A language model sees a randomly drawn Mathlib
  declaration and writes a query of a given form and length. A judge from another
  model family must accept it. The 160 `name` queries are made by a program.
- **Real questions (800).** A language model rewrites the opening request of a Lean
  Zulip thread as a search query. Declarations named in the replies are proposed
  answers, and the query is kept if the judge accepts one of them.
- **Extra answers.** The top results of six systems were graded without showing
  which system returned them, which added 2,026 answers on 1,253 queries.

The [method](https://github.com/lean-explore/lean-explore-bench/blob/main/docs/method.md)
has the details and the known limits.

## Licence and citation

CC BY 4.0. The answers are names of declarations in Mathlib, which is under the
Apache License 2.0.

The benchmark is described in [our paper](https://arxiv.org/abs/2612.00494).

```bibtex
@misc{asher2026leanexplorebench,
  title         = {{LeanExplore Bench}: A Benchmark for Lean 4 Declaration Search},
  author        = {Asher, Justin and Pellegrino, Pietro},
  year          = {2026},
  eprint        = {2612.00494},
  archivePrefix = {arXiv},
  primaryClass  = {cs.LG},
  url           = {https://arxiv.org/abs/2612.00494}
}
```
