# Project contributions

This is an AI-assisted research and engineering project led by Benedek. The links document what was implemented and measured. They do not independently authenticate who typed a line of code.

| Benedek’s contribution | Where it affected the work |
|---|---|
| Proposed applying the idea of expert routing to blocks of a dense model and learning which computations can be omitted from full-model runs. | [Routing experiments and failure analysis](Methode.md). Aggressive skipping lost 44 correct answers in 144 development cases. |
| Required comparison to the unchanged model, full responses, separate quality dimensions, and explicit treatment of quality preservation as a hypothesis. | [Frozen replication plan](V22-plan.md) and [HIP records](../data/measurements.csv). The per-category quality target remains open. |
| Directed experiments on token features, a dynamic vocabulary, multi-token prediction and flexible verification. | [Token gating](../src/token_gate.cpp) and [tree verification](../src/verify_tree.cpp). These excerpts illustrate the implementation choices made by the coding agents. |
| Took up the external reviewer's suggestion to benchmark available alternatives. Required all five arms, disclosed mismatches, separate backend baselines and publication regardless of which method won. | [Pre-run commit](https://github.com/bennyboy0409/glimmer-lab/commit/17625587112f03e598a6a3f6d14dd34bfafc00e2) and [all 130 Vulkan measurements](../results/vulkan/). |
| Requested a technical comparison of the larger DFlash-2 drafter and our smaller approach, and a test combining block verification with our own work. | [Source analysis and four-task follow-up](../results/layout/). The structured branch uses a rule, so its result cannot be credited to a miniature neural network. |

The AI agents translated these directions into mathematical choices, wrote and debugged the code, prepared datasets, trained the prediction heads, operated the benchmarks and produced the statistical analyses and documentation. Benedek directed the research questions, priorities and evaluation decisions. These contributions do not imply sole implementation or invention of speculative decoding.
