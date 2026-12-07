<p align="center"><b>English</b> · <a href="README.md">العربية</a></p>

# Lesson 07 exercise solutions

<img src="../../assets/mascot/thumbs-up.gif" alt="The course mascot giving a thumbs up" width="150" align="right">

## Exercise 1: results that do not repeat each other

The solution is in [`ex1_diverse_results.py`](ex1_diverse_results.py). The idea in one line:

```text
score = λ · relevance − (1 − λ) · (highest similarity to a picked chunk)
```

1. **Take more candidates than you need** (ten), then pick four of them, one at a time.
2. **Relevance** is the hybrid score divided by the top score, so the first hit has relevance 1.
3. **Repetition** is the highest similarity between a candidate and what was already picked, using the vectors the index already holds, so nothing is embedded again.
4. **λ = 1** is plain ranking and **λ = 0** is pure variety. The test shows that two near-identical chunks no longer take the first two places together.

## Exercise 2: memory that forgets on purpose

The solution is in [`ex2_expiring_memory.py`](ex2_expiring_memory.py). Three points:

1. **It inherits from `MemoryStore` instead of rewriting it**, so every safety rule (approval, refusing secrets, atomic writes) stays as it was.
2. **The clock is a parameter** (`now`), so the test does not depend on today's date.
3. **Filter on read, delete on request:** `active_chunks` hides expired notes at once, and `purge` removes them from the file. A note saved with `keep=True` never expires.

## Exercise 3: RAG, or the whole pages?

**Decision: send the whole pages, with prompt caching.**

1. **The size is small:** 30 thousand tokens is a small part of a context window that holds a million, so there is nothing to choose between.
2. **The content barely changes:** the request prefix stays the same, so the cache stays valid across a thousand questions a day, and cache reads cost far less than normal input. (At the time of writing, on Claude Opus 5.5: input is 4 dollars per million tokens and cache reads are 0.20 dollars. Check the pricing page before you base a decision on these numbers.)
3. **No retrieval misses:** when the model sees every page, no answer is lost because the search did not find it.

When do you move to RAG? When the pages become thousands, change every day, or every customer has their own files.

---

<p align="center"><a href="../../docs/en/07-memory-rag/README.md">Back to Lesson 07</a></p>
