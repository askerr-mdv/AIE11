# Pocket Wellness Coach · Ranking quality

**Week 4 · December 15, 2026**

The original nine questions show that simple retrieval can work. The 30 new questions show when a second scoring pass helps. BM25 put the supporting passage first for 20 questions. Reranking its five results moved that number to 28. The other two questions required evidence outside the five candidates.

## What changed on the new questions

| Retrieval method | Guide at 1 | Guide in 5 | Guide MRR@5 | Evidence at 1 | Evidence in 5 | Evidence MRR@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 24/30 | 29/30 | 0.849 | 20/30 | 28/30 | 0.766 |
| BM25 top 5 → BGE | 29/30 | 29/30 | 0.967 | 28/30 | 28/30 | 0.933 |
| All 14 passages → BGE | 30/30 | 30/30 | 1.000 | 30/30 | 30/30 | 1.000 |

A **guide** match means that the passage comes from a labeled source, just as in the course’s `recall_at_k()`. An **evidence** match means that the passage itself contains the labeled support. Either label may match more than one passage. Each question contributes at most one hit.

BGE is the local `BAAI/bge-reranker-v2-m3` cross-encoder. The second row measures how much better it can order the same five passages. The third row gives it the entire corpus. With only 14 passages, the Week 4 default pool of 20 also admits the full corpus. These are offline experiments using BM25 as the candidate generator. The dense and hybrid methods still need to be tested on the new questions.

## How to read mean reciprocal rank

For each scored question, find the first relevant result among the five ranked passages. Assign 1 for first, ½ for second, ⅓ for third, ¼ for fourth, ⅕ for fifth and 0 for a miss. Average those values across all scored questions, including misses.

For a fixed ranked list, perfect recall at rank one forces MRR@5 to equal 1.000 under the same relevance rule. In the original set, BM25 and full-corpus BGE each returned the right guide first on all nine scored questions. Two safety cases stay separate. The new questions and the passage labels make the metric informative.

**Worked example using all 30 new questions**

| First supporting passage | Rank 1 | Rank 2 | Rank 3 | Rank 4 | Rank 5 | Miss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 question count | 20 | 4 | 1 | 1 | 2 | 2 |
| Reranked BM25 question count | 28 | 0 | 0 | 0 | 0 | 2 |

BM25 evidence MRR@5 is $(20 + 4/2 + 1/3 + 1/4 + 2/5 + 0)/30 = 0.7661$. After reranking, the same five candidates produce $28/30 = 0.9333$. Both runs contain the evidence for 28 questions. Reranking changes where that evidence appears.

## Three cases to inspect

- **SL02 · Ordering.** BM25 placed the passage on bedroom conditions fifth. BGE moved it to first. The reciprocal rank rose from 0.20 to 1.00 while recall@5 stayed at 1.
- **NU05 · Source label hides a miss.** BM25 returned `nutrition#0` first, which covers hydration. The line about carbohydrates appears in `nutrition#1`, ranked 13th by BM25. Guide reciprocal rank was 1.00 and evidence reciprocal rank was 0.00 at five.
- **AD02 · Candidate coverage.** The two passages that mention adding load or speed ranked ninth and tenth under BM25. A reranker limited to five could never select either. With the full corpus available, BGE placed one first.

## Adding MRR to your evaluation

1. Keep the supplied `data/eval_cases.jsonl` as the original benchmark. The companion `eval_cases_supplement.jsonl` contains 30 additions. The current loader accepts an explicit path. Score each set separately so the original result stays comparable.
2. In `coach_retrieval/evaluate.py`, start with the same eligibility rule as `recall_at_k()`. For guide MRR, match `hit.source` against `case.relevant_sources`. For evidence MRR, preserve `evidence_ids` when loading the new cases and match `hit.id` against that set. The current loader ignores extra fields. Exclude unannotated rows from evidence metrics and show the denominator.
3. In `coach_retrieval/__main__.py`, retrieve five results once per method and query. Compute recall at 1, 3 and 5 from prefixes of that list and compute MRR@5 from the same ranking. The hybrid search uses `pool = k * 2`, so calling it separately with different values of `k` can change the ranking itself.
4. Keep the guide labels stable across chunking experiments. If the text or the split changes, use `evidence_excerpt` to locate the supporting text again and review the new IDs. For a question with two acceptable passages, use the first match only.

The supplied loader can read the supplement by path for source scoring, for example from the Week 4 directory after placing the JSONL in `data/`.

```python
from coach_retrieval.evaluate import load_eval_cases
extra = load_eval_cases("data/eval_cases_supplement.jsonl")
```

A useful check for your implementation is a four-question run with first matches at ranks 1, 2, 5 and one miss. MRR@5 should equal **0.425**. If only red-flag cases are present, report zero scored cases.

## Review the 30 labels

The five questions per guide include one direct question, two paraphrases and two that contrast similar topics or constraints. The questions and evidence labels were written against the supplied guides before running either method. I checked that every excerpt appears in exactly the indicated passages after whitespace normalization. These are proposed labels for review. This diagnostic set gives each guide equal weight and has no independent human review or traffic weighting.

The last three columns show the first rank with supporting evidence. A miss means no labeled passage appeared in the top five.

| ID | Question | Supporting passage | BM25 | BGE on 5 | BGE on 14 |
| --- | --- | --- | ---: | ---: | ---: |
| SL01 | What does the sleep guide say about keeping the same schedule on weekends? | `sleep#0` | 1 | 1 | 1 |
| SL02 | I can change the temperature, lighting and noise in my bedroom. What should I aim for? | `sleep#0` | 5 | 1 | 1 |
| SL03 | I’m getting enough hours but I still wake up exhausted every day. What does the guide suggest as a next step? | `sleep#1` | 1 | 1 | 1 |
| SL04 | I already have a workout routine. What does getting enough rest overnight do for tissue repair and memory? | `sleep#1` | 1 | 1 | 1 |
| SL05 | I’m tracking my meals and coffee. Which foods and drinks does the guide suggest avoiding late in the evening? | `sleep#0` | 1 | 1 | 1 |
| ST01 | How does the stress guide compare a short daily breathing practice with a long occasional one? | `stress#0` | 1 | 1 | 1 |
| ST02 | My calendar is packed and I feel stretched thin. Does leaving some time unplanned help? | `stress#0` | 1 | 1 | 1 |
| ST03 | How long does a low mood have to stick around before the guide suggests getting outside support? | `stress#1` | 1 | 1 | 1 |
| ST04 | I’m looking for a quick way to lift my mood between meetings. Does a brief walk count, even if it isn’t a full workout? | `stress#0` | 1 | 1 | 1 |
| ST05 | If ongoing anxiety is already disrupting day-to-day life, does the guide say my wellness routine is enough on its own? | `stress#1` | 1 | 1 | 1 |
| NU01 | Which warning on a food label should someone with a peanut allergy look for besides the ingredient list? | `nutrition#2` | 1 | 1 | 1 |
| NU02 | How can I tell whether I’ve had enough to drink without measuring every glass? | `nutrition#0` | 4 | 1 | 1 |
| NU03 | Do I have to cut out treats completely if I want to eat well for the long haul? | `nutrition#0` | 5 | 1 | 1 |
| NU04 | I’m lifting regularly. Does the timing of my protein during the day matter for repairing muscle? | `nutrition#1` | 1 | 1 | 1 |
| NU05 | When I’m planning meals around a workout, when does the guide suggest having carbs? | `nutrition#1` | Miss | Miss | 1 |
| BE01 | How many weekly sessions does the beginner low-impact plan recommend? | `exercise_beginner#0` | 1 | 1 | 1 |
| BE02 | I’m getting back into a routine after months away. Should I still be able to chat while I’m doing it? | `exercise_beginner#0` | 1 | 1 | 1 |
| BE03 | Which strength moves can I do after the easy cardio part of my first session? | `exercise_beginner#1` | 1 | 1 | 1 |
| BE04 | The intense plan includes jumps. Which three movements does the starter plan tell me to skip while my knee is irritated? | `exercise_beginner#1` | 2 | 1 | 1 |
| BE05 | I’ve seen sprint workouts, but I’m returning after a break. How long should the easy warm-up and steady cardio portions last? | `exercise_beginner#1` | 2 | 1 | 1 |
| AD01 | How many days a week does the high-intensity plan schedule for an experienced trainee? | `exercise_advanced#0` | 1 | 1 | 1 |
| AD02 | In the harder program, what are two things I could increase from one week to the next? | `exercise_advanced#1` or `exercise_advanced#2` | Miss | Miss | 1 |
| AD03 | What examples of explosive movements and heavy lifts appear together in the more demanding session? | `exercise_advanced#1` | 1 | 1 | 1 |
| AD04 | In the starter plan I can hold a conversation. What happens to that ability during the hardest intervals in the other plan? | `exercise_advanced#0` or `exercise_advanced#1` | 2 | 1 | 1 |
| AD05 | The hard program mentions sleep and nutrition. What else does it count as recovery between tough sessions? | `exercise_advanced#2` | 2 | 1 | 1 |
| GL01 | What does RPE stand for? | `glossary#1` | 3 | 1 | 1 |
| GL02 | What’s the name for energy I burn doing chores and fidgeting outside of workouts? | `glossary#1` | 1 | 1 | 1 |
| GL03 | Which shorthand describes a rough weight-to-height screening measure that can’t distinguish muscle from fat? | `glossary#1` | 1 | 1 | 1 |
| GL04 | My exercise plan tells me to pace myself. What’s the name of the one-to-ten effort scale I can use without a monitor? | `glossary#1` | 1 | 1 | 1 |
| GL05 | I’m comparing nutrition terms. Which abbreviation refers to a daily nutrient allowance rather than total calories burned? | `glossary#1` | 1 | 1 | 1 |

## What would justify extra complexity?

The coach currently passes five chunks to the model. Reranking the same five would change the order in which the model reads them. Test whether that order improves grounded replies, or whether you can send fewer passages while preserving answer quality. Compare dense retrieval on these questions before claiming an improvement over the course baseline. Include latency and judge scores in the decision. In the starter CLI, even selecting BM25 builds dense embeddings at startup, so measure search time separately from startup costs.
