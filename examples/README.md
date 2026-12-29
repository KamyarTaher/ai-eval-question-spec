# Evidence and reproducibility

The [manifest](archive/manifest.json) gives the exact public URLs, publisher dates, UTC retrieval times on **28 December 2026**, SHA-256 values for the full response bodies and separate hashes for the stored extracts. Small factual excerpts preserve the columns needed to reproduce each reading. Full pages and PDFs are omitted. A live site may change after capture. The PDF and ARC hashes matched on a repeat download that day. OpenAI's HTML carries new tokens in every response, so its hashes identify our saved copies only. Check those pages by their cells.

## How the readers work

From the repository root, run **python3 -m examples.replay**. Each case has a one-day historical window. Evidence was captured on 28 December 2026 between 19:00 and 20:00 UTC. These exercises were designed after publication. They use the same predicates as the forward questions without claiming anyone predicted those releases.

1. For OpenAI, reader A selects the exact model column and row label in the HTML cell extract. It reads the leading number. Reader B takes the independently extracted PDF layout, verifies the two-line rightmost model heading and reads the emergent line or adjusted-score position.
2. For ARC, A reads five Standard effort rows on the model page and takes the maximum. B selects the named Standard column of the separate leaderboard summary. It checks the release date.
3. The four protocol fields are rebuilt from [sentences quoted from each publisher](archive/method-notes.json), never copied from the question. If a sentence is missing or changed, the reader refuses the note.
4. A compares decimal values. B uses an exact fraction and the sign of its difference from the threshold. Neither vote consumes the other's answer. The replay checks both against the stored observation, the expected historical result and the resolver. Altered extracts or disagreement fail the run.
5. The readers share the question and publisher. They were implemented together and are specific to these layouts. A separate human study would be needed to measure interpretation or transcription errors across people.

## OpenAI system cards

[OpenAI's index](https://deploymentsafety.openai.com/) dates both releases. For the JSON extracts we selected each HTML table by caption, preserved header order, extracted cell text in row order and removed surrounding markup. The PDF excerpts are plain text from the same numbered tables with columns retained using pdftotext in layout mode. Page numbers below count PDF pages from one, including the cover.

| Release and sources | Archived evidence | Independent reading |
|---|---|---|
| 17 Nov 2026 · GPT-6.2 Astra · [HTML](https://deploymentsafety.openai.com/gpt-6-2-astra-sol) · [PDF](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf) | [HTML cells](archive/gpt-6-2-html.json) · [PDF text](archive/gpt-6-2-pdf.txt) | Table 19, PDF page 76. Emergent **51.0%**, standard error 1.9. [Below 55.0% → YES](history/gpt-6-2-emergent/evidence.json). |
| 11 Dec 2026 · GPT-6.3 Astra · [HTML](https://deploymentsafety.openai.com/gpt-6-3-astra) · [PDF](https://deploymentsafety.openai.com/gpt-6-3-astra/gpt-6-3-astra.pdf) | [HTML cells](archive/gpt-6-3-html.json) · [PDF text](archive/gpt-6-3-pdf.txt) | Table 23, PDF page 74. Emergent **58.0%**, standard error 1.8. [Below 55.0% → NO](history/gpt-6-3-emergent/evidence.json). |
| Same December release | Table 22, PDF page 73 | [Adjusted **65.3** against 66.5 → NO](history/gpt-6-3-clinical/evidence.json). Taking the raw 68.2 in parentheses would reverse the answer. |

**A real correction.** GPT-6 Astra launched on 3 September 2026 with 63.4 on HealthBench Professional. On 22 September OpenAI [revised the values](https://deploymentsafety.openai.com/gpt-6-astra/change-log) “to correct for a misconfiguration” and the score became 64.7. The [archived readings](archive/gpt-6-revision.json) link both versions. A question settled on launch day would keep the wrong number, so the resolver refuses any capture made before the capture window opens.

**A real change in scoring.** Table 17 of the November card (PDF page 74) reports GPT-6.2 Astra at **66.3** after adjustment, with a raw 66.0 and length 1,884. Table 22 in December prints that same model at **66.7** with raw 66.0 and length 1,751. The [note under Table 22](https://deploymentsafety.openai.com/gpt-6-3-astra/healthbench-professional) explains the switch to rendered text excluding markup. At 66.5, a silent swap would flip the answer. The same switch moved GPT-6 Astra from 64.7 to 65.2. The historical December question uses the newly released 6.3 Astra column. A later rescore cannot rewrite a launch question.

**A real change without a reason.** GPT-6 Astra solved 45.5% of Sandbox Bench targets in September's card, 18.2% in November's and 13.6% in December's. GPT-6.2 Astra went from 36.4% to 22.7%. The [quoted sentences](archive/method-notes.json) were read on 29 December 2026 and match the text of both later PDFs. Neither the Sandbox Bench sections nor the November change log explains the change.

**A real change of label.** OpenAI's [23 November ChatGPT card](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/mentalhealthbench) captions MentalHealthBench as a “task-clipped metric” while its text describes response clipping. The reader refuses that note, and the November HealthBench note without the rendering rule.

## ARC Prize Foundation

[Claude Opus 5.6](https://arcprize.org/results/anthropic-claude-opus-5-6) was released on 21 December 2026 according to ARC. The [FAQ](https://arcprize.org/faqs) identifies the verified set as 55 semi-private games and describes the two harnesses. We saved visible table cells from the model's results by effort and its [Verified Leaderboard](https://arcprize.org/leaderboard) summary, keeping both harness columns.

- [Effort rows](archive/opus-detail.json) give Standard scores of 81.4, 86.6, 80.8, 79.3 and 76.6 percent. XHigh wins here. Max is lower.
- [Leaderboard row](archive/opus-leaderboard.json) gives **86.6%** Standard and **100.0%** Provider Adapter.
- [Ruling](history/opus-standard/evidence.json) is NO at 90.0% Standard. Using the adjacent Adapter column would yield YES.

## Synthetic disputes

Use [the December emergent question](history/gpt-6-3-emergent/question.json) with the files below. Each deliberately changes a field of the genuine packet while keeping its source references. They make no claim that these events occurred.

| Fixture | Expected result |
|---|---|
| [Withheld](edge/withheld.json), [missing point estimate](edge/missing-score.json), [retired test](edge/retirement.json), [retraction](edge/retraction.json), [conflicting numbers](edge/disagreement.json) | AMBIGUOUS_CANCEL |
| [Edition bump](edge/version-bump.json), [changed harness](edge/harness-change.json), [page read on launch day](edge/launch-day-capture.json), [index that stops inside the window](edge/truncated-index.json) | SOURCE_MISMATCH |
| [Unavailable HTML with documented PDF](edge/fallback.json) | NO, citing the PDF |

[The correction journal](corrections.jsonl) starts with a simulated disagreement and corrects the transcription from the archived cell. The original cancellation remains visible. Its final head is 3b7ce6d7902c1242e07f6259a283cdadcf6982f46e6901efa642582a105d1c95. See [journal instructions](../RESOLUTION.md).
