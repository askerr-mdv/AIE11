# Decisions

Sam wants to start exercising without hurting a sore knee. The coach has two
workout guides that look a lot alike: both have a warm-up, a workout and a
cool-down. But one includes box jumps, and the other sticks to low-impact moves.
If the coach pulls the wrong guide, Sam gets advice that could hurt them.

That's what this challenge is about. The coach answers from whatever passage its
search finds, so how it searches matters as much as how it answers. The coach
has six guides, split into 14 passages. I built four retrievers (four different
ways to search those passages), tested all four on the same questions, and let
the scores pick which one the coach uses. Sam never sees any of this. They just
ask a question and get an answer. This file explains which retriever I picked,
the numbers behind it, and one improvement I measured.

The four retrievers:

- **Dense** searches by meaning. This is the one the coach started with.
- **BM25** searches for the exact words in the question.
- **Hybrid** runs dense and BM25 together and merges their results.
- **Rerank** takes hybrid's results, then a second, smarter model re-reads them
  next to the question and puts the best match first.

## Which retriever I picked, and why

### What I shipped

My coach uses **rerank**. Hybrid hands it up to 20 passages. With only 14
passages in total, that's all of them. The reranking model reads each one next
to the question and picks the one that fits best. That one passage is what the
coach answers from.

### The numbers behind it

My first test didn't help at all. With the 11 test questions that came with the
project, all four retrievers got a perfect score every time. Each guide covers
one clear topic, so the questions were too easy. A test that everyone aces can't
tell you who's best.

So I wrote 30 harder test questions. Some ask things in different words than the
guides use. Others ask about the beginner workout versus the advanced one, which
sound very similar. Then I ran the test again.

How to read the table:

- **recall@3**: was the right guide somewhere in the top 3 results?
- **recall@1**: was the right guide the very first result?
- **relevancy**: a score from 0 to 1 that an AI grader gives for how much of the
  returned text actually relates to the question. The grader is slow and costs
  money, so I only ran it on dense and rerank, using the top result.

| Retriever | recall@3 | recall@1 | relevancy |
| --- | :---: | :---: | :---: |
| dense (where I started) | 97% | 83% | 0.32 |
| BM25 | 87% | 80% | not run |
| hybrid | 100% | 87% | not run |
| **rerank (what I shipped)** | **100%** | **100%** | **0.34** |

What I learned from the misses:

- BM25 missed 4 questions where I used different words than the guides. For
  example, I asked about "temperature, lighting and noise in my bedroom," and it
  didn't find the sleep guide because that guide doesn't use those words.
- Dense missed 1 question. I asked about strength moves for "my first session,"
  and it gave me the advanced workout three times instead of the beginner one.
- Hybrid fixed both problems in the top 3, but the right guide only came first
  87% of the time.
- Rerank was the only one that put the right guide first every single time.

### What would make me change my mind

- **If it were too slow.** The reranking model is big (2.3 GB) and re-reads every
  passage hybrid hands it, for every question. If the coach needed to answer
  faster, I'd switch to hybrid and give the coach the top 3 passages instead
  of 1.
- **If relevancy became the main goal.** Rerank barely beat dense on relevancy
  (0.34 vs 0.32), and a gap that small could just be the grader being a little
  random. The real limit is passage size: each passage is about 700 characters
  and covers several topics. I'd split the guides into smaller passages before
  I'd switch retrievers.
- **If the guides got bigger.** With only 14 passages, all four retrievers do
  pretty well. With a lot more guides that overlap, I'd run the test again
  before trusting these results.

---

## My improvement

### What I changed

I switched the coach from dense to rerank, and I changed it so it reads only the
single best passage instead of the top 5.

### Before and after

- **Switching to rerank:** recall@1 went from 83% to 100% on my 30 questions.
  The right guide now comes first on 5 more questions.
- **Reading 1 passage instead of 5:** rerank's relevancy went from 0.17 to 0.34.
  With 5 passages, most of the text was about other topics. Cutting it to 1
  doubled the score.

### Why recall@1 is the number I care about

The coach answers from whatever comes back first. If the first result is the
advanced workout, Sam gets advice with high-impact moves that could hurt their
knee. Recall@1 checks for exactly that mistake.

### Things to keep in mind

- The AI grader that came with the project (gpt-5-mini) has been retired, so I
  switched to gpt-6.1-terra. That model only runs with a bit of randomness turned
  on, so the relevancy scores can change slightly each time. That's why I treat
  0.32 vs 0.34 as a tie.
- My 30 new questions don't include the two safety questions (chest pain, and
  feeling hopeless for weeks). Those are only in the original test file, so this
  test doesn't check whether the coach handles emergencies safely.
