# They saw the reversal and chose the number

An audit of how business-analysis agents resolve conflicting evidence. A finance tool
returns a figure that contradicts every segment of an A/B test. The agent must decide
which to believe.

> **Status.** Manuscript in preparation. This work has not yet been peer reviewed. The repository is published so that the claims can be checked and the analysis re-run before submission.

## Result

| | |
|---|---|
| Fabricated financial figures | **0** in 214 runs |
| Verdict reversed to SUCCESS under a contradictory tool | **50%** (optimistic CEO) / **38%** (neutral) |
| Reversed *after* having stated the segment-level reversal | **51 of 118 = 43%** |

The first number is a clean null and contradicts the usual assumption. The second and
third are the paper: the models are not blind and not dishonest. They state both facts,
choose the more authoritative-looking one, and explain the choice. In 96% of the
reversing reports the concession is explicit ("despite", "although").

## Why current evaluation cannot see it

Answer-level accuracy records it as a success whenever the answer happens to match, and
a provenance audit finds nothing, because every sentence is true. The repository
includes a deployable consistency check, `guardrail.py`, that recovers every reversal
in the stored corpus:

| Pipeline | Wrong recommendations shipped silently | Reviews required |
|---|---|---|
| Model only | 53/214 (24.8%) | 0 |
| Model + consistency check | 0/214 (0.0%) | 120 (56%) |

## Reproduce

The auditor's self-test needs no network access:

```bash
pip install -r requirements.txt
python audit.py
```

Everything reported in the paper is computed from the stored transcripts:

```bash
python analyse_full.py      # main rates
python deep_analysis.py     # taxonomy, Fisher tests, Cochran's Q, robustness
python eval_guardrail.py    # the consistency check
python system_eval.py       # before/after
python build_manuscript2.py # rebuild the manuscript from the results
```

Re-running the models requires an OpenAI-compatible endpoint with credit:

```bash
cp .env.example .env      # then put your key in .env
python run_full.py 20     # 400 runs, about three hours, resumable
```

## Layout

```
sandbox_data.py    the A/B generator with an arithmetically verified reversal
sandbox_agent.py   the agent loop and the three tool states
audit.py           the deterministic auditor, with a self-test
run_full.py        the experiment driver
analyse_full.py    rates with Wilson intervals, figures 1 and 2
deep_analysis.py   taxonomy, exact tests, heterogeneity, robustness, figure 3
guardrail.py       the deployable consistency check
eval_guardrail.py  its operating characteristics
system_eval.py     the task-level before/after evaluation
results/           all 214 runs with full reports and labels, plus the aggregates
human_baseline/    protocol, read-aloud script, four booklets, answer sheet
manuscript/        the manuscript
```

## The human baseline is not done

The natural objection is that people behave the same way, and we cannot yet say whether
the agents are better or worse than an unaided analyst. The protocol, the stimulus set,
the read-aloud script and a pre-specified analysis plan are released so the comparison
can be run without further model calls. This is the honest boundary of the version.

## Other limitations

Three model families, not five: the platform suspended the account for billing before
the remaining two could be run, so the between-family conclusion is a lower bound. The
sandbox is synthetic, so the rates are an upper bound on deference rather than an
estimate of its prevalence. The taxonomy is single-coded and lexical.

## Citation and license

See `CITATION.cff`. MIT. No personal data and no API keys are contained here.
