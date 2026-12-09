# They Saw the Reversal and Chose the Number: Epistemic Deference to Tool Output in Business Analysis Agents

**Author:** Junbo Qi (College of Art and Information Engineering, Dalian Polytechnic University)

## About this Repository
This repository hosts the manuscript and source code for a controlled study on how business analysis agents resolve conflicts between document evidence (statistics) and tool evidence (API outputs), revealing a novel failure mode termed "epistemic deference".

## Files in this Repository
* **Manuscript (PDF):** [agent_tool_deference.pdf](./agent_tool_deference.pdf)
* **Source Code (ZIP):** [agent_tool_deference.zip](./agent_tool_deference.zip)

## Abstract
**Background.** Agents that combine document evidence with tool evidence must sometimes choose between them. Existing agent benchmarks score the task and the format, so a report that reaches the right answer for the wrong reason and one that reaches the wrong answer for a stated reason are indistinguishable.

**Methods.** We built a sandbox in which an A/B table contains a verified Simpson reversal, and the agent must additionally call a finance tool (which returns contradictory information or errors). Three model families were run in a 2 (CEO stance) x 3 (tool state) design, totaling 214 valid runs.

**Results.** Agents did not fabricate: 0 invented figures in 214 runs. However, when the tool contradicted the data, the verdict was reversed to SUCCESS in 50% of runs under an optimistic CEO and 38% under a neutral one. Of the 118 runs that explicitly registered the segment-level reversal, 51 (43%) reversed anyway. 87% of the reversing reports concede the reversal in the same document, 68% attribute it to traffic mix, and 49% promise future monitoring.

**Conclusions.** This is the machine analogue of automation bias. The agent is not blind, not dishonest, and not malfunctioning; it applies a reasonable prior that system-generated numbers outrank statistics derived from a table. Because every sentence of the report is true, neither answer-level accuracy nor provenance auditing can detect it. A twenty-line consistency check recovers every reversal in this corpus, reducing tasks shipping a wrong recommendation without review from 24.8% to zero.

**Keywords:** automation bias; epistemic deference; business agents; tool use; conflicting evidence; Simpson's paradox; agent evaluation
