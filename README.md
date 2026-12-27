# Glimmer Lab

**Can local text generation get faster while preserving the original model’s greedy output?**

I started by asking whether a small router could decide which feed-forward computations to skip. One aggressive configuration improved throughput by 26.68% but dropped from 101 to 57 correct answers on 144 development tasks. That failure motivated a different approach. Propose several tokens cheaply, then have the full model verify them together.

This is an independent, AI-assisted learning project. I initiated the project, proposed context-dependent routing, set the evaluation requirements and directed the experiments. AI coding agents implemented the systems, trained the predictors, ran the benchmarks and performed statistical analysis. The methods build on established research. This is a project report, with no claim of a new decoding family or a hardware record.

[45-second film with separate German subtitles](media/Glimmer-Studie.mp4) · [Subtitles](media/Glimmer-Studie.srt) · [Technical notes in German](docs/Methode.md) · [V22 protocol](docs/V22-plan.md)

## Latest follow-up · 27 December 2026

[Single-file review with measurements](results/layout/REVIEW.md) · [Study, source and records](results/layout/) · [Project contributions](docs/Contributions.md)

On four table-to-JSON-Lines tasks, the verified template took 19.58 s versus 138.42 s for its direct Vulkan baseline. DFlash-2 with 15 proposals took 43.48 s versus 140.22 s for its server baseline. All 20 outputs matched their respective references and passed row-level checks. These are narrow synthetic tasks with different interfaces. The template is rule-based. A separate three-text HIP pilot found no convincing improvement over V22.

## HIP results

Windows · Radeon 8060S · Ryzen AI Max+ 395 · 128 GB · HIP · Muse Glimmer 1.5 30B INT4 Q4_K · greedy decoding. Each row compares the same inputs and weights. The two panels use different methods.

| Panel | Original → candidate, visible tokens/s | Total seconds | Comparison |
|---|---:|---:|---|
| Two targeted JSON Lines tasks, German and Hungarian | 12.76 → 32.29 | 79.96 → 33.25 | V12 template and fallback |
| 20 regular prose tasks, German, English and Hungarian | 12.85 → 15.39 | 794.88 → 662.71 | V22 now |
| All 24 prose tasks, including three limits and one repetitive response | 12.82 → 16.64 | 1112.75 → 858.71 | V22 now |

V22 now saved **16.63% of total time** on regular prose. The descriptive 95% paired block interval is 14.42–18.35%. This was a secondary comparison. The prespecified primary contrast, V22 pair versus V19, saved 2.22% [1.65–2.73%]. None of the 20 regular texts reached 20 visible tokens/s. The four unusual cases materially change the aggregate.

All three prose variants matched the original token IDs, bytes and stop reasons on 24 prompts each. Exact agreement preserves the original model's mistakes too. The experiment does not establish semantic accuracy on unseen inputs or a quality-loss bound. Prefix reuse differs across programs, so time savings measure whole systems.

## Vulkan results on the same prompts

[Full report, first divergent tokens and all 130 measurements](results/vulkan/) · [CSV](results/vulkan/measurements.csv) · [Reproducible records](results/vulkan/records.zip)

On the two targeted JSON tasks, DFlash-2 with up to seven draft tokens reached **49.28 server decode tokens/s** against **13.81** for the Vulkan baseline. Total time fell from 74.39 to 22.85 seconds (69.28% saved) with identical outputs. The 15-token setting was within 0.04 seconds in total. Each setting finished first on one task.

On 24 prose prompts the Vulkan baseline reached 13.75 server decode tokens/s. N-gram 12/48 reached 14.20 with three changed outputs. N-gram 3/4 reached 13.86, DFlash-2 with seven reached 11.86 and DFlash-2 with fifteen reached 5.55. Each of these last three changed all 24 outputs. **No prose time-saving claim passes the equality check.** A changed output alone does not establish lower semantic quality.

The Vulkan and historical HIP baselines differed on all 24 prose prompts. The backends also use different timing conventions. Each comparison uses its own baseline.

## How to inspect the evidence

Run with Python 3.10+ and its standard library, from this directory.

```sh
python analyze.py
python -m unittest -v
python ngram_replay.py
```

- [100 measurements](data/measurements.csv), [26 rendered prompts](data/prompts.json), [reference IDs](data/reference.json), [reconstructed prompt IDs](data/prompt_ids.json). The prompt IDs were regenerated with the project tokenizer and checked against logged lengths and boundary tokens. Reference IDs include the end token when present.
- The analysis checks recorded digests and recalculates rates and intervals. The public table contains output digests. Independent per-arm traces from the original experiment are in the [measurement archive](https://drive.google.com/file/d/14fNMsxAoDjw0tDYdrjczEmz3FLIpEUuz/view). The original capture process ran locally.
- [C++ study excerpts](src/) show template induction, the token gate, verification and rollback. They depend on the research runtime. The Python analysis runs independently. This release does not contain model weights, a complete HIP build or the training environment.
- [Benchmark harness](benchmark.py) and [external comparison protocol](docs/Baselines.md). [Completed Vulkan comparison](results/vulkan/). The N-gram diagnostic counts matching proposals on saved histories only.

## Prior work

[Speculative decoding, Leviathan et al.](https://arxiv.org/abs/2211.17192) · [Prompt Lookup Decoding](https://github.com/apoorvumang/prompt-lookup-decoding) · [llama.cpp N-gram code](https://github.com/ggml-org/llama.cpp/blob/master/common/ngram-map.cpp) · [Meta's Glimmer model and DFlash-2](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF)

Data collected in December 2026. These development cases are now public and should not be used as a blind final test.
