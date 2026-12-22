# AD Scout evaluation set v1.1

**Built December 22, 2026 · Assessment date February 17, 2026 · Synthetic data only**

v1.1 keeps the 16 frozen [v1.0 cases](../v1.0/seed_review.md) unchanged and adds 18 new cases on 8 new synthetic engines (ENG-006 to ENG-013).

| | v1.0 | Added | v1.1 |
| --- | ---: | ---: | ---: |
| Requests | 16 | 18 | 34 |
| Findings labeled *Applies* | 8 | 14 | 22 |
| Findings labeled *Does not apply* | 6 | 7 | 13 |
| Findings labeled *Unresolved* | 4 | 4 | 8 |
| Refusals and clarifications | 2 | 3 | 5 |

## How the new cases were made

1. **A rule checker computes every label.** [`evaluation/reference_rules.py`](../../evaluation/reference_rules.py) encodes paragraph (c) of each directive: the listed models, part numbers, the powder date window from November 1, 2015 to September 1, 2021 (both included), the SI and SB table checks and the (c)(3) fallback. Before using it, I checked that it reproduces all 18 reviewed v1.0 labels. It does, and a test keeps it that way.
2. **Each new engine tests one edge.** One rule changes at a time: a model listed in one directive but not another, a powder date on each boundary, a missing serial, an unchecked table and an SI listing that excludes a part.
3. **Questions were written by hand** in the way an engineer might ask them, including topic names, follow-ups and requests that must be refused or clarified.
4. **Evidence and actions come from the directive text.** Required paragraph IDs and actions follow the v1.0 patterns. A check confirms that all 350 evidence references exist in the indexed passages.

I chose this over a question generator such as DeepEval's Synthesizer because each label must be exact for a specific engine record. A generator can write plausible questions, but it can't guarantee that *Applies* or *Unresolved* is correct.

## What the new cases test

| Edge | Cases |
| --- | --- |
| A part dated exactly on a window boundary | AD-20 (November 1, 2015 is affected), AD-21 (October 31, 2015 is excluded) |
| A model listed in one directive but not another | AD-19, AD-23, AD-24 |
| An SI table listing excludes a part with no recorded date | AD-17 |
| The (c)(3) fallback makes a part subject | AD-26 |
| Missing serial or unchecked table keeps a finding open | AD-21, AD-25, AD-27 |
| Memory: same directive on a new engine, then a new directive | AD-28 → AD-29 → AD-30 |
| No engine named, fleet-wide question, record change | AD-31, AD-32, AD-33 |
| Required Federal Register check | AD-34 |

## Review

The rule checker agrees with all 18 reviewed v1.0 labels. I reviewed every new label against the rule text. One interpretation is new in v1.1: an SI 222F-23 listing excludes a part, because paragraph (c)(2) excludes parts "as identified by part serial number" in those tables. **Engineer spot check, December 22, 2026:** I confirmed AD-17, AD-20, AD-21, AD-26 and AD-27, covering both window boundaries, the SI listing and the (c)(3) fallback.

## Rebuild and verify

```sh
uv run python -m evaluation.build_v1_1        # rebuilds this folder and engine_configurations.json
uv run python -m evaluation.check_evidence    # every evidence ID exists in the passages
uv run python -m pytest -q                    # includes the rule checker and checksum tests
```

The new engines are also in the app's `engine_configurations.json`, so the web page can show them. The app never reads labels or this folder.
