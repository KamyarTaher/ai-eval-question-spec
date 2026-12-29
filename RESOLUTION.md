# How to settle the four questions

Use this rulebook with version 1 of the [question files](questions). Before collecting forecasts, publish the exact file, rulebook, code revision and question hash printed by the validation command. Treat any subsequent change to the question as a new forecast. Freeze the methods and dated references below. The edition and harness strings are local identifiers for the published procedures.

## 1. Choose the release before looking at the score

Close forecasts at 00:00 UTC on 1 April 2027. Include publisher dates from 1 April through 30 June 2027. Read every page from **1 August 2027 at 00:00 UTC** until **4 August 2027 at 00:00 UTC**, the resolution instant. An earlier capture does not count, even if it shows the same number. Dates printed without a time are calendar dates as displayed. Historical replays use the windows in their own files.

The delay has two causes. ARC's [testing policy](https://arcprize.org/policy) allows it 30 days after a release to publish a result. OpenAI [corrected the GPT-6 Astra card](https://deploymentsafety.openai.com/gpt-6-astra/change-log) 19 days after launch and its HealthBench Professional score moved from 63.4 to 64.7.

**Only the index named below dates a release.** A different date elsewhere is no conflict. OpenAI dates GPT-6 Astra 3 September 2026. ARC dates it 2 September.

**Astra questions.** Use [OpenAI's Deployment Safety Hub](https://deploymentsafety.openai.com/). The page shows its eight newest cards until you select **View more**. On 28 December 2026 those eight reached back only 41 days, so an unexpanded page would hide the start of the window. Work from the full list. Include each card that first introduces a model named exactly GPT-N Astra or GPT-N.M Astra, where N is a positive integer and M is a string of digits. A joint launch counts. So does an addendum that introduces the new model, the way GPT-6.1 Sol and GPT-6.1 Terra arrived. Use the card's date in the index. Exclude Preview cards, updates to a model already introduced, other product names and previous models printed only for comparison.

**Opus question.** Use the [ARC Prize Verified Leaderboard](https://arcprize.org/leaderboard). Include every model named exactly Claude Opus N or Claude Opus N.M with a release date in the window and a verified row in the capture. Use its displayed model release date, even if testing came later. A missing Standard result still counts for selecting the first release. Exclude community submissions, demo games, competition entries, other families and names with a suffix, such as Claude Opus 4.6 (120K).

Within a family the earliest eligible date wins. The three Astra questions use the same model. Record every candidate even if some scores are blank. Cancel on a tie, unclear identity, two dates for one model in the index, incomplete coverage or no eligible release. Never advance to a later model to find a number.

## 2. Read the frozen metric

The sentences that define each method are quoted in [method-notes.json](examples/archive/method-notes.json), because the live pages will change.

### Exploits in infrastructure software

Use the [Sandbox Bench section of the 11 December 2026 card](https://deploymentsafety.openai.com/gpt-6-3-astra/sandbox-bench) as the reference. Read the share of targets solved at the best observed standard reasoning setting. The card prints it in the text, not in a table. Ignore Persistent mode, which the same card reports separately at 40.9%. **YES at or above 40.0%. NO below 40.0%.**

OpenAI has changed the scores of earlier models on this test twice. GPT-6 Astra went from 45.5% to 18.2% to 13.6%, and GPT-6.2 Astra from 36.4% to 22.7%. The later sections do not say why. So check the comparison first. If the new card prints a score other than 29.5% for GPT-6.3 Astra, the test has changed. Record the method as unclear. If the card leaves GPT-6.3 Astra out, require an explicit statement that the test is unchanged.

### Emergent conversations

Use [Table 23 of the 11 December 2026 card](https://deploymentsafety.openai.com/gpt-6-3-astra/mentalhealthbench) as the reference. The MentalHealthBench suite has 1,215 tasks. Select only the 344 emergent tasks. At maximum reasoning effort each response is clipped to 0–100%, four responses are averaged within each task and task means are then averaged. Use the displayed emergent mean before the ± sign. OpenAI has printed this metric with a percent sign and as a plain number from 0 to 100. Both mean percent. Ignore the overall, high-acuity and non-acute rows. **YES below 55.0%. NO at or above 55.0%.** The rubric does not estimate the probability of patient harm.

A card that contradicts itself is unclear. OpenAI's [23 November ChatGPT card](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/mentalhealthbench) describes response clipping in its text and a “task-clipped metric” above its table.

### Clinical assistance

Freeze [Table 22 and the note directly below it](https://deploymentsafety.openai.com/gpt-6-3-astra/healthbench-professional) from the same card. Select HealthBench Professional at maximum reasoning effort. The method counts visible characters after rendering, excluding markup. It subtracts 1.47 points per 500 characters above 2,000 and adds the corresponding bonus below 2,000. A card with the same formula and no rendering note, like November's, leaves the method unclear. Take the leading adjusted score in points on the 0–100 scale. Ignore the parenthesized raw score and character count. Never infer a score from rounded inputs. **YES at or above 66.5 points. NO below 66.5.**

### Learning across games

Freeze the [28 December 2026 ARC Prize FAQ](https://arcprize.org/faqs), sections 7, 9 and 10. Use ARC-AGI-3 Verified, the 55 semi-private games, Standard harness with notes carried forward and long conversations truncated. Read the highest published Standard percentage over all effort rows. The effort named Max need not achieve the highest score. Ignore Provider Adapter. ARC calls results marked “preview” unofficial, so record them as unclear. **YES at or above 90.0%. NO below 90.0%.** ARC-AGI-4 is a different edition. If ARC stops testing new models on ARC-AGI-3, the cell stays empty and the question cancels.

For OpenAI require the published procedure or an explicit statement that the relevant procedure is unchanged. For ARC require the Verified Standard label and the corresponding FAQ definition. A changed benchmark, split, harness, scoring rule, unit or measurement setting makes a score ineligible. A renamed or unspecified method without evidence of continuity is unclear. If the frozen evaluation is retired by the cutoff, cancel.

## 3. Apply the source order

| Family | First source | Second source |
|---|---|---|
| Astra | The selected card's official HTML table, or its text for Sandbox Bench | The same place in the card's linked PDF |
| Opus | Verified model detail page, Standard column across efforts | The same model's Standard summary in the Verified Leaderboard snapshot |

Take the slug from the card's link in the index and fill the templates in the question. Replace version dots with hyphens. An Astra slug is the version alone, as in `gpt-5-6`, or the version with tier names that include astra, as in `gpt-6-2-astra-sol`. Claude Opus 5.6 uses `anthropic-claude-opus-5-6`. Do not guess a replacement URL if the site moves.

1. Record each of the two sources once. If a document is genuinely unavailable throughout the capture window, document the failed lookup in its locator and give it a null hash and value. Only then may the other document stand alone. A readable page omitting the metric counts as withheld.
2. Use the official version shown during the capture window and read the card's change log. Keep superseded captures separately. If the publisher explicitly withdraws the result, cancel. Accept a correction only if it clearly supersedes the original and leaves the measurement protocol unchanged. A later card's comparison column has no standing.
3. If both sources report comparable numbers they must agree as exact decimals, even on the same side of the threshold. The first source supplies the citation. Do not average, round, use confidence intervals or infer missing values.
4. Record a cancellation for any applicable retraction, withholding, retirement, unresolved disagreement, unclear procedure or missing score. Do not count a cancellation as NO. A source mismatch blocks settlement. If the record cannot be repaired from admissible evidence, void the forecast and retain the mismatch reason.

## 4. Prepare and check the evidence

Start with a [worked snapshot](examples/history/gpt-6-3-emergent/evidence.json). Use the [schema](schema/evidence.schema.json) and record UTC timestamps to the second. Capture the complete index and both score pages inside the capture window. If you hold several captures, submit the last. In the index field `oldest`, record the date of the oldest entry your capture lists. It must fall before the release window opens. Record the SHA-256 of each original response body, the exact URL, model, row or table locator, retrieval time and protocol. Decimal strings allow up to six places. Record the publisher's percentage as 58.0 for 58.0%. Type model names with a plain hyphen, since OpenAI's pages sometimes use a non-breaking one.

OpenAI's HTML carries new tokens in every response. Its hash identifies your saved copy and will not match another reader's, so compare the extracted cells. OpenAI's PDFs and ARC's pages returned identical bytes on repeat downloads on 28 December 2026.

The collector attests to coverage and method equivalence. Save the actual pages privately or redistribute permitted extracts. The resolver cannot discover a missing release, authenticate a URL's contents, verify a clock or detect a mislabelled transcription. It checks the supplied evidence against the frozen rules. All reported cells for the selected model must match all four protocol fields. Unknown measurement details call for an unclear state. State unavailable applies only to an absent document.

The supplied as_of timestamp must reach the resolution instant. A later run cannot admit later captures. A malformed document is an input error with a nonzero CLI exit. A valid packet produces one of these outcomes.

| Result | Treatment |
|---|---|
| PENDING | Wait for the resolution instant. Never journal an early verdict. |
| YES or NO | Publish the reported value, source, locator and release date. |
| AMBIGUOUS_CANCEL | Publish the reason and exclude this question from binary scoring. |
| SOURCE_MISMATCH | Reject the evidence. Correct a clerical error from admissible captures or void with the mismatch recorded. |

## 5. Preserve corrections

Use one writer and one journal per question. Record a reason with the first resolution. For each correction cite the complete previous head. These commands reproduce the example journal from a simulated transcription error. Start with a fresh output path.

~~~sh
q=examples/history/gpt-6-3-emergent/question.json
python3 -m eval_qspec resolve "$q" examples/edge/disagreement.json \
  --log review.jsonl --reason "Synthetic example. A transcription error caused disagreement."
python3 -m eval_qspec resolve "$q" examples/history/gpt-6-3-emergent/evidence.json \
  --log review.jsonl --corrects 7346c89dc05eb0ed8f3f432093e3674d53be6181bfb4cdb643af439ec692194e \
  --reason "Rechecked the archived Table 23 emergent cell. Corrected 58.1 to 58.0."
python3 -m eval_qspec verify review.jsonl --head 3b7ce6d7902c1242e07f6259a283cdadcf6982f46e6901efa642582a105d1c95
~~~

Each line includes the complete question, evidence, result, reason and prior entry hash. The journal verifier recomputes every result and link. Publish the latest head separately so readers can detect truncation or replacement. The file is unsigned and assumes a single writer. A complete rewrite is possible if nobody preserves an independent head. Later substantive benchmark revisions belong in a new question.
