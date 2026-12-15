# Decisions

Sam wants to start exercising without hurting a sore knee. The coach has two
workout guides that look a lot alike: both have a warm-up, a workout and a
cool-down. But one includes box jumps, and the other sticks to low-impact moves.
If the coach pulls the wrong guide, Sam gets advice that could hurt them.

That's what this challenge is about. The coach answers from whatever passage its
search finds, so how it searches matters as much as how it answers. I built four
ways to search the coach's six guides, tested all four on the same questions,
and let the scores pick which one the coach uses. Sam never sees any of this.
They just ask a question and get an answer. This file explains which search
method I picked, the numbers behind it, and one improvement I measured.

## Which retriever I picked, and why

### What I shipped

My coach uses the **rerank** retriever. It works in two steps. First, it does a
quick search that mixes two methods: one that searches by meaning, and one that
matches exact words. That gives me 20 possible passages. Then a second, smarter
model reads each of those 20 next to the question and picks the one that fits
best. That one passage is what the coach answers from.

### The numbers behind it

My first test didn't help at all. With the 11 test questions that came with the
project, all four retrievers got a perfect score every time. The coach's notes
are small (14 chunks of text across 6 files), and each file covers one clear
topic, so the questions were too easy. A test that everyone aces can't tell you
who's best.

So I wrote 30 harder test questions. Some ask things in different words than the
notes use. Others ask about the beginner workout versus the advanced one, which
sound very similar. Then I ran the test again.

How to read the table:

- **recall@3**: was the right file somewhere in the top 3 results?
- **recall@1**: was the right file the very first result?
- **relevancy**: a score from 0 to 1 that an AI grader gives for how much of the
  returned text actually relates to the question.

| Retriever | recall@3 | recall@1 | relevancy (top 1) |
| --- | :---: | :---: | :---: |
| dense (meaning search, where I started) | 97% | 83% | 0.32 |
| BM25 (exact-word search) | 87% | 80% | - |
| hybrid (both mixed together) | 100% | 87% | - |
| **rerank (what I shipped)** | **100%** | **100%** | **0.34** |

What I learned from the misses:

- The exact-word search missed 4 questions where I used different words than the
  notes. For example, I asked about "temperature, lighting and noise in my
  bedroom," and it didn't find the sleep file because that file doesn't use
  those words.
- The meaning search missed 1 question. I asked about strength moves for "my
  first session," and it gave me the advanced workout three times instead of the
  beginner one.
- Mixing the two fixed both problems in the top 3, but the right file only came
  first 87% of the time.
- Rerank was the only one that put the right file first every single time.

### What would make me change my mind

- **If it were too slow.** The reranking model is big (2.3 GB) and has to read 20
  passages for every question. If the coach needed to answer faster, I'd switch
  to hybrid and give the coach the top 3 passages instead of 1.
- **If I cared more about relevancy.** Rerank barely beat the meaning search
  (0.34 vs 0.32), and a gap that small could just be the grader being a little
  random. I think the real problem is that each chunk of text is about 700
  characters long and covers several topics. Splitting the notes into smaller
  pieces would probably help more than switching retrievers.
- **If the notes got bigger.** With only 14 chunks, all four retrievers do pretty
  well. With a lot more notes that overlap, I'd run the test again before
  trusting these results.

---

## My improvement

### What I changed

My coach started out with dense search, which finds passages by meaning. I
switched it to rerank, and I changed the coach so it reads only the single best
passage instead of the top 5.

### Before and after

- **recall@1 went from 83% to 100%** on my 30 questions. The right file now comes
  first on 5 more questions.
- **Relevancy went from 0.17 to 0.34** when the coach gets 1 passage instead of 5.
  With 5 passages, most of the text was about other topics. Cutting it to 1
  doubled the score.

### Why recall@1 is the number I care about

The coach answers from whatever comes back first. Sam, the person using the
coach, has a bad knee. If the first result is the advanced workout, Sam gets
advice with high-impact moves that could hurt them. recall@1 checks for exactly
that mistake.

### Things to keep in mind

- The AI grader that came with the project (gpt-5-mini) has been retired, so I
  switched to gpt-6.1-terra. That model only runs with a bit of randomness turned
  on, so the relevancy scores can change slightly each time. A small gap like
  0.32 vs 0.34 is basically a tie.
- My 30 new questions don't include the two safety questions (chest pain, and
  feeling hopeless for weeks). Those are only in the original test file, so this
  test doesn't check whether the coach handles emergencies safely.
