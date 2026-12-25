# lean-explore-bench

A benchmark for search engines that find Lean 4 declarations in Mathlib.

[![Paper](https://img.shields.io/badge/arXiv-2612.00494-b31b1b?logo=arxiv&logoColor=white)](https://arxiv.org/abs/2612.00494)
[![Dataset](https://img.shields.io/badge/Hugging_Face-Dataset-ffd21e?logo=huggingface)](https://huggingface.co/datasets/project-numina/lean-explore-bench)
[![Leaderboard](https://img.shields.io/badge/LeanExplore-Leaderboard-2563eb)](https://www.leanexplore.com/research/benchmark)
[![License](https://img.shields.io/badge/License-Apache_2.0-green)](LICENSE)

It has 3,200 queries, each with one or more correct answers, in four equal buckets:
names and keywords, natural language, formal statements and proof states, and
questions from Lean Zulip threads. The score is the mean of the four buckets.

## Results

Each test query scores 1/n, where n is the position of the first correct result
among the first ten, and 0 if there is none (MRR@10). In brackets, the share of
queries where the first result is correct.

| Bucket | Lumen | Lean Finder | LeanSearch | Octo Search | LeanExplore | BM25 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Names and keywords | 0.94 (0.91) | 0.83 (0.76) | 0.75 (0.63) | 0.70 (0.58) | 0.67 (0.52) | 0.43 (0.31) |
| Natural language | 0.97 (0.96) | 0.93 (0.88) | 0.82 (0.72) | 0.75 (0.64) | 0.63 (0.48) | 0.22 (0.13) |
| Formal | 0.97 (0.96) | 0.92 (0.89) | 0.80 (0.69) | 0.71 (0.59) | 0.28 (0.15) | 0.46 (0.30) |
| Real questions | 0.81 (0.76) | 0.66 (0.58) | 0.58 (0.47) | 0.52 (0.42) | 0.36 (0.27) | 0.15 (0.11) |
| **Score** | **0.93 (0.90)** | **0.83 (0.78)** | **0.74 (0.63)** | **0.67 (0.56)** | **0.48 (0.36)** | **0.31 (0.21)** |

Lumen is the development version of LeanExplore, not yet released; the LeanExplore
column is the current hosted service. LeanExplore, LeanSearch and Lean Finder were
queried from 11 to 13 November 2026, and Octo Search on 28 November 2026, each with
its default settings.

## Use it

```sh
pip install git+https://github.com/lean-explore/lean-explore-bench huggingface_hub
hf download project-numina/lean-explore-bench --repo-type dataset --local-dir bench
leb score bench --engine myengine --split test
```

The last command scores `bench/runs/myengine.jsonl`, which you write: one line per
query in `bench/queries/test.jsonl`, with the declarations your engine returns.

```json
{"id": "a067a6f76126", "documents": ["dite_prop_iff_or", "dite_eq_ite"]}
```

## Know before comparing

- A correct answer that no engine above returned is not labelled, and counts as a
  miss. BM25's scores are lower bounds for this reason.
- Every answer existed in Mathlib before January 2026, so older indexes are not
  penalized.
- Queries and labels come from language models and are not yet reviewed by people.
- No search query from LeanExplore's users is in the benchmark.

## Where things are

| | |
| --- | --- |
| [Method](docs/method.md) | How the queries and answers were made |
| [Evaluation](docs/evaluation.md) | Grades, metrics, adding an engine |
| [Dataset card](docs/dataset-card.md) | Files and fields of the dataset |
| `src/lean_explore_bench/engines/` | One file per engine |
| `src/lean_explore_bench/builder/` | The code that built the benchmark |

## Citation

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

The code is under Apache 2.0 and the dataset under CC BY 4.0.
