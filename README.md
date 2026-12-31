# AI evaluation questions that two readers can settle

**Try a ruling offline.** From the repository root, run
`python3 -m examples.replay` with Python 3.9 or newer. Two programs
read different presentations of the same publisher data. On the four
[archived examples](examples/README.md) both return YES, NO, NO, NO
in the printed order. This checks consistency on saved examples. No
independent human agreement or forecast accuracy has been measured.

**Which dates apply?** The four April–June 2027 questions below are
prototype specifications. A later forecasting window would get separate
dated questions before forecasts open. The examples and the dates in
this snapshot stay reproducible.

## Why dates matter

OpenAI has published three scores for GPT-6 Astra on Sandbox Bench, its test of whether a model can exploit flaws in infrastructure software: [**45.5%**](https://web.archive.org/web/20260903193434/https://deploymentsafety.openai.com/gpt-6-astra) on launch day, [**18.2%**](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/sandbox-bench) in November and [**13.6%**](https://deploymentsafety.openai.com/gpt-6-3-astra/sandbox-bench) in December. The later sections do not say why. The change decides whether the newest model got better. GPT-6.3 Astra scored 29.5%, against 36.4% for GPT-6.2 Astra on the November card and 22.7% for the same model on the December card.

GPT-6 Astra also has three scores on HealthBench Professional, and there OpenAI explains the changes: [**63.4**](https://web.archive.org/web/20260903193434/https://deploymentsafety.openai.com/gpt-6-astra) on launch day, [**64.7**](https://deploymentsafety.openai.com/gpt-6-astra/change-log) after a correction 19 days later and [**65.2**](https://deploymentsafety.openai.com/gpt-6-3-astra/healthbench-professional) once the December card counted characters differently. ARC Prize lists Claude Opus 5.6 at [**86.6%** and **100.0%**](https://arcprize.org/results/anthropic-claude-opus-5-6) on ARC-AGI-3, one score per test setup.

A forecast that names only the model and the benchmark could be settled with any of them. This project fixes the release, method, source and reading date before forecasts open.

Each question also names the decision it informs, a threshold and its cancellation rules. The offline Python resolver checks a dated evidence packet and records the ruling. It makes no predictions or network requests.

## Try a past release

Run from this directory with Python 3.9 or newer. No runtime packages, keys or installation are required.

~~~sh
python3 -m examples.replay
python3 -m eval_qspec validate questions/*.json
case_dir=examples/history/gpt-6-3-emergent
python3 -m eval_qspec resolve "$case_dir/question.json" "$case_dir/evidence.json"
python3 -m eval_qspec resolve "$case_dir/question.json" examples/edge/launch-day-capture.json
python3 -m eval_qspec verify examples/corrections.jsonl
~~~

The first resolution returns NO at 58.0%. The predicate is strictly below 55.0%. The second returns SOURCE_MISMATCH because the page was read on launch day, before any correction could appear.

| Published release | Metric | Reader A | Reader B | Predicate | Ruling |
|---|---|---:|---:|---|---|
| [GPT-6.2 Astra, 17 Nov 2026](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/mentalhealthbench) | MentalHealthBench, emergent | 51.0% | 51.0% | < 55.0% | YES |
| [GPT-6.3 Astra, 11 Dec 2026](https://deploymentsafety.openai.com/gpt-6-3-astra/mentalhealthbench) | MentalHealthBench, emergent | 58.0% | 58.0% | < 55.0% | NO |
| [GPT-6.3 Astra, 11 Dec 2026](https://deploymentsafety.openai.com/gpt-6-3-astra/healthbench-professional) | HealthBench Professional, adjusted | 65.3 | 65.3 | ≥ 66.5 | NO |
| [Claude Opus 5.6, 21 Dec 2026](https://arcprize.org/results/anthropic-claude-opus-5-6) | ARC-AGI-3 Standard | 86.6% | 86.6% | ≥ 90.0% | NO |

These are retrospective checks. Two software readers extract scores separately from different publisher renderings and vote using different numeric routines. They share a frozen question and the same underlying publisher. Agreement tests reproducibility on these extracts. Human agreement, accuracy of the original evaluations and forecasting skill remain unmeasured. See [source notes and failure cases](examples/README.md).

## Four questions for April to June 2027

Close forecasts before **1 April 2027 at 00:00 UTC**. Count releases dated 1 April through 30 June inclusive. Read the evidence from 1 August and settle on **4 August 2027 at 00:00 UTC**. The wait leaves room for late results and corrections. The [resolution rules](RESOLUTION.md) apply to all four. These are proposed questions. No platform or safety organization has endorsed them.

| Question | Why the answer matters |
|---|---|
| [Will the first new GPT Astra reach 40.0% on Sandbox Bench at a standard reasoning setting?](questions/cyber.json) | A team that relies on sandboxes would test the hardened ones first. The question names the December version of the test and voids itself if the next card prints a different score for GPT-6.3 Astra. |
| [Will the first new GPT Astra score below 55.0% on emergent MentalHealthBench conversations?](questions/emergent.json) | A fall below this level would shift limited review capacity toward urgent conversations. The last two launch scores straddle it. |
| [Will that Astra reach 66.5 length-adjusted points on HealthBench Professional?](questions/clinical.json) | A clear measurement rule matters when deciding whether to pay for a blinded review. Changing how visible characters were counted moved GPT-6.2 Astra across this line, from 66.3 to 66.7. |
| [Will the first eligible Claude Opus reach 90.0% on ARC-AGI-3 Standard?](questions/standard.json) | No system on the board had done so by 28 December 2026. Three already showed 100.0% with a Provider Adapter. If Standard also nears the ceiling, a team could prioritize a harder test. |

The thresholds are proposed triggers for allocating evaluation effort. They establish no clinical safety standard or general capability threshold. The three Astra questions share release risk.

**Cancellation risk.** Forecasters should price it. Report cancellations alongside answered questions.

- **Astra.** OpenAI released three Astra cards from September to December 2026. All three report HealthBench Professional and Sandbox Bench. The first, GPT-6 Astra, has no MentalHealthBench result. Both later cards changed the Sandbox Bench scores of earlier models. The tripwire would have voided that question both times.
- **Opus.** Six models with an exact Claude Opus name reached the board in 2026. One, Claude Opus 5.5, has no ARC-AGI-3 score. ARC also [targets the first quarter of 2027](https://arcprize.org/faqs) for ARC-AGI-4 and may stop testing new models on ARC-AGI-3.

## Inspect or extend

- [Question schema](schema/question.schema.json) and [evidence schema](schema/evidence.schema.json) describe the JSON files. The [Python checks](eval_qspec/spec.py) also enforce dates, source order and cross-field constraints. A question whose text and threshold disagree is rejected.
- [Resolver](eval_qspec/resolver.py) and [journal](eval_qspec/audit.py) use the standard library. The person collecting evidence must check publication dates, completeness, method equivalence and any withdrawals.
- [Historical evidence](examples/archive/manifest.json) includes source URLs, dates and hashes. [Examples](examples/README.md) explain how the two readers select cells.
- Run the tests with pytest installed. CI pins pytest and both actions, and covers Python 3.9, 3.11 and 3.14.

~~~sh
pytest -W error
python3 -W error -m tests.mutations
~~~

The mutation check changes one decision at a time in memory, including boundary comparisons, source order, release selection, capture dates and retraction handling. A surviving change fails the check.

## Authorship and use

AI models wrote most of the code, tests and draft documentation for Clashware Sàrl. Original code, questions and documentation are released under the [MIT License](LICENSE). The small source extracts in the archive are attributed to OpenAI and the ARC Prize Foundation. Their underlying publications and benchmarks remain subject to their respective terms.
