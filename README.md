# Tax-aware rebalancing: a pre-registered study

> **Simulated prices only. This is not tax or investment advice.** The tax rules are our reading of Indian law, not an official one.

For someone in India who holds shares directly: does deciding each rebalancing trade by weighing tax, charges and risk beat good simple habits, after everything is paid?

**Result: a <!-- m:verdict -->tie<!-- /m -->.** The trade-by-trade engine came out <!-- m:gap -->-0.008<!-- /m -->% a year against the simple habits, with a 95% interval of <!-- m:range -->-0.035 to +0.017<!-- /m -->, over <!-- m:histories -->5,000<!-- /m --> simulated histories. We had said in advance that anything smaller than 0.10% a year either way is a tie.

| At a glance | |
|---|---|
| Simulated histories | **<!-- m:histories -->5,000<!-- /m -->** |
| Engine against the simple habits, % a year (95% interval) | **<!-- m:gap -->-0.008<!-- /m -->** (<!-- m:range -->-0.035 to +0.017<!-- /m -->) |
| Predictions that were right | **<!-- m:right -->8<!-- /m --> of <!-- m:predictions -->14<!-- /m -->** |
| Side checks at Rs 10 lakh that are ties | **<!-- m:side_ties -->14<!-- /m --> of <!-- m:side_count -->18<!-- /m -->** |

- **Pre-registered.** The question, rules, settings, verdict lines and predictions were fixed in [PREREGISTRATION.md](PREREGISTRATION.md) and tagged `preregistration` before any ledger, tax, simulation or rule code existed. Later changes are dated amendments at the end of that file.
- **One rule changed after the study had begun.** See [the harvest rule](#the-harvest-rule-changed-after-the-study-began).
- **Predictions:** <!-- m:right -->8<!-- /m --> of <!-- m:predictions -->14<!-- /m --> were right and <!-- m:wrong -->6<!-- /m --> were wrong. All are [listed below](#predictions-against-results).
- **The verdict is about this one engine.** It doesn't show that no engine could do better.

Every result number in this file is written by `scripts/readme_numbers.py` from the files in `results/`, between hidden markers. The charts are drawn by `scripts/charts.py` from the same files and the registered predictions. CI fails if a number or a chart drifts.

## What was compared

The investor starts with Rs 10 lakh in 20 shares, adds 1% of that each month for 10 years, then sells everything and pays all the tax. (A lakh is 100,000 and a crore is 10 million.) Each share's target is an equal part of the portfolio, 5% with 20 shares. Other taxable income is Rs 30 lakh a year. Each step below adds one habit to the step before it, and all steps see the same prices.

| Step | Rule |
|---|---|
| 0 never sell | Split new money equally. Never sell |
| 1 yearly | Also bring every share back to its target each April |
| 2 bands | Instead of the yearly date, sell a share down to target when it passes 1.4 times its target (the 7% line) |
| 3 new money first | Put new money into the lowest shares before testing the line |
| 4 wait | Don't sell purchases that would pay short-term tax, unless the share passes 3 times its target |
| 5 harvest losses | Each March, sell and rebuy to use losses, when the tax saved is worth the cost |
| 6 use the yearly limit | Each March, also realise gains that fit in the tax-free Rs 1.25 lakh |
| 7 full engine | Replace the line and the waiting rule with a calculation, share by share: sell a part now, sell later, or don't sell |

**The measure** is the guaranteed amount an investor would accept instead of the uncertain final wealth (the certainty equivalent), turned into a yearly return. It depends on how cautious the investor is. The main case uses caution level 3 (constant relative risk aversion), and levels 2 and 5 are shown beside it.

## The main case, step by step

Rs 10 lakh, with new money, caution level 3. Amounts are averages in Rs lakh, and "worst 5%" is the average of the worst 5% of histories.

<!-- m:steps_chart -->
![Chart of each step's gap to the step before. The full engine measures -0.008% a year against the simple habits (95% interval -0.035 to +0.017), inside the tie zone of -0.10 to +0.10. This is the only verdict. No other step's measured gap reaches the win line at +0.25, though the interval for yearly crosses it.](docs/img/steps.svg)
<!-- /m -->

<!-- m:steps_table -->
| Step | Guaranteed amount, % a year | Gap to the step before (95% interval) | Average final wealth | Worst 5% | Largest weight | Tax | Charges |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 never sell | 4.066 |  | 51.75 | 12.85 | 28.8% | 6.24 | 0.16 |
| 1 yearly | 4.278 | +0.212 (+0.097 to +0.332) | 51.92 | 12.74 | 16.4% | 5.30 | 0.29 |
| 2 bands | 4.164 | -0.114 (-0.190 to -0.048) | 51.82 | 12.64 | 11.7% | 5.22 | 0.30 |
| 3 new money first | 4.179 | +0.015 (-0.009 to +0.037) | 51.90 | 12.66 | 11.7% | 5.26 | 0.29 |
| 4 wait | 4.212 | +0.033 (+0.024 to +0.042) | 52.13 | 12.68 | 12.3% | 5.22 | 0.29 |
| 5 harvest losses | 4.213 | +0.000 (+0.000 to +0.001) | 52.14 | 12.68 | 12.3% | 5.22 | 0.29 |
| 6 use the yearly limit | 4.235 | +0.022 (+0.010 to +0.034) | 52.34 | 12.67 | 12.7% | 4.98 | 0.32 |
| 7 full engine | 4.227 | -0.008 (-0.035 to +0.017) | 52.57 | 12.68 | 14.4% | 5.09 | 0.32 |
<!-- /m -->

- **Only step 7 over step 6 gets a verdict.** Every other gap is a description.
- **Wealth and risk side by side.** The engine's average final wealth is a little higher (Rs <!-- m:average_seven -->52.57<!-- /m --> lakh against <!-- m:average_six -->52.34<!-- /m -->). It also lets a single share grow larger (<!-- m:weight_seven -->14.4%<!-- /m --> against <!-- m:weight_six -->12.7%<!-- /m -->). The guaranteed amount comes out about the same.
- **No single history decides the main result.** Looked at after the result: leaving out any one history moves the gap only between <!-- m:main_without -->-0.011 and +0.002<!-- /m -->.

## Predictions against results

Written before any code and judged on the measured gaps, without their intervals. Gaps are in % a year.

<!-- m:predictions_chart -->
![Chart of predicted against measured gaps for the seven steps. Five fell in the predicted band. Two missed: bands (predicted +0.00, measured -0.11) and using the yearly limit (predicted +0.35, measured +0.02).](docs/img/predictions.svg)
<!-- /m -->

<!-- m:predictions_table -->
| Comparison | Predicted | Measured | Result |
| --- | --- | --- | --- |
| Step 1 over step 0: yearly | +0.20, small gain | +0.212, small gain | right |
| Step 2 over step 1: bands | +0.00, tie | -0.114, loss | **wrong** |
| Step 3 over step 2: new money first | +0.05, tie | +0.015, tie | right |
| Step 4 over step 3: wait | +0.05, tie | +0.033, tie | right |
| Step 5 over step 4: harvest losses | +0.00, tie | +0.000, tie | right |
| Step 6 over step 5: use the yearly limit | +0.35, win | +0.022, tie | **wrong** |
| Step 7 over step 6: full engine | +0.03, tie | -0.008, tie | right |
| Step 6 over step 5 at Rs 50 lakh | about +0.10 | -0.004 | **wrong** |
| Step 6 over step 5 at Rs 1 crore | about +0.05 | -0.007 | **wrong** |
| Step 7 over step 6 at Rs 50 lakh | tie | +0.119, small gain | **wrong** |
| Step 7 over step 6 at Rs 1 crore | tie | +0.128, small gain | **wrong** |
| Step 3 over step 2, no new money | almost nothing | +0.000, but see [below](#without-new-money-the-tables-cant-be-read) | right |
| Winners keep rising, 1.0% a month | step 0 gains on every other step | it gains on 7 of 7 | right |
| Past losers catch up, 0.5% a month | step 0 loses to every other step | it loses to 7 of 7 | right |
<!-- /m -->

- **The clearest miss** is using the yearly tax-free limit: <!-- m:limit_predicted -->+0.35<!-- /m --> predicted, <!-- m:limit_found -->+0.02<!-- /m --> measured. Average tax did fall, from Rs <!-- m:limit_tax -->5.22<!-- /m --> lakh to <!-- m:limit_tax_after -->4.98<!-- /m -->, but that was worth far less to this investor than we expected.
- For step 6 at the two larger sizes we had predicted a gain of a certain size, not a band. No gain appeared, so both count as wrong.
- One "right" is empty: with no new money, step 3's gap is zero only because both guaranteed amounts are zero.

## Larger portfolios

Step 7 over step 6 with new money, % a year (95% interval). The verdict belongs to Rs 10 lakh at caution level 3 only.

<!-- m:sizes_table -->
| Starting amount | Caution level 2 | Caution level 3 | Caution level 5 |
| --- | --- | --- | --- |
| Rs 10 lakh | +0.025 (+0.011 to +0.039), tie | -0.008 (-0.035 to +0.017), tie | -0.054 (-0.277 to +0.062), unclear: loss, tie |
| Rs 50 lakh | +0.135 (+0.115 to +0.154), small gain | +0.119 (+0.097 to +0.141), unclear: tie, small gain | +0.049 (+0.010 to +0.107), unclear: tie, small gain |
| Rs 1 crore | +0.147 (+0.126 to +0.167), small gain | +0.128 (+0.104 to +0.152), small gain | +0.050 (-0.012 to +0.142), unclear: tie, small gain |
<!-- /m -->

At caution level 3 the engine measures <!-- m:size_50 -->+0.12<!-- /m --> at Rs 50 lakh and <!-- m:size_100 -->+0.13<!-- /m --> at Rs 1 crore. **These small gains are descriptions, not verdicts.** At Rs 50 lakh the interval also reaches into the tie band. We had predicted a tie at both sizes. Our own label for a small gain is "probably not worth the effort".

## Side checks

Each changes one setting of the main case; the last two rows switch the surcharge off at the larger sizes. All use new money and caution level 3. **They are descriptions, not verdicts, and none can replace the main result.**

<!-- m:side_chart -->
![Chart of the full engine's gap to the simple habits in 20 side checks. At Rs 10 lakh, 14 of 18 are ties. The 20-year gap of +0.34 stands out, but one history makes most of it. Against habits that sell at 1.2 times the target the gap is +0.10; against habits that sell less, the engine measures behind, at -0.09 and -0.11. All three are unclear. The two checks at larger sizes, with the surcharge off, are small gains below the win line.](docs/img/side.svg)
<!-- /m -->

<!-- m:side_table -->
| One setting changed | Step 7 over step 6, % a year (95% interval) | Band |
| --- | --- | --- |
| 5 years | -0.011 (-0.041 to +0.029) | tie |
| 20 years | +0.340 (+0.047 to +0.474) | unclear: tie, small gain, win |
| 10 shares | -0.032 (-0.066 to +0.001) | tie |
| 30 shares | +0.016 (-0.002 to +0.036) | tie |
| Single-share volatility 35% | +0.020 (+0.000 to +0.044) | tie |
| Winners keep rising, 0.5% a month | -0.012 (-0.035 to +0.009) | tie |
| Winners keep rising, 1.0% a month | -0.035 (-0.058 to -0.012) | tie |
| Past losers catch up, 0.5% a month | +0.008 (-0.019 to +0.031) | tie |
| No failures | +0.002 (-0.017 to +0.022) | tie |
| Failures 1.2% a year | +0.017 (-0.005 to +0.039) | tie |
| Loss on a failed company reduces tax | -0.018 (-0.045 to +0.005) | tie |
| Sell line 1.2 x target | +0.099 (+0.080 to +0.120) | unclear: tie, small gain |
| Sell line 1.8 x target | -0.090 (-0.133 to -0.050) | unclear: loss, tie |
| Sell down to the 7% line | -0.106 (-0.143 to -0.071) | unclear: loss, tie |
| Waiting cap 2 x target | -0.010 (-0.033 to +0.011) | tie |
| Waiting cap 4 x target | -0.007 (-0.034 to +0.017) | tie |
| Other income Rs 2 lakh | -0.016 (-0.042 to +0.007) | tie |
| Surcharge off | -0.003 (-0.030 to +0.022) | tie |
| Surcharge off, Rs 50 lakh | +0.135 (+0.112 to +0.157) | small gain |
| Surcharge off, Rs 1 crore | +0.147 (+0.123 to +0.172) | small gain |
<!-- /m -->

At Rs 10 lakh, <!-- m:side_ties -->14<!-- /m --> of <!-- m:side_count -->18<!-- /m --> are ties. "Unclear" means the interval crosses one of the lines set in advance.

**The engine's place depends on how the simple rule is set.** The engine measures <!-- m:line_low -->+0.10<!-- /m --> against habits that sell at 1.2 times the target, <!-- m:line_high -->-0.09<!-- /m --> against habits that sell at 1.8 times, and <!-- m:line_down -->-0.11<!-- /m --> against habits that sell only down to the 7% line instead of to the target. So against simple rules that sell less than ours, the engine measures behind, though both of those bands are unclear. We didn't pick our rule's settings after seeing this, and we don't change them now.

### 20 years with new money: one history makes most of the gap

*Looked at after the result. Not registered.*

The 20-year gap of <!-- m:long_gap -->+0.34<!-- /m --> looks like the engine's best result. It mostly comes from history <!-- m:long_history -->73<!-- /m -->, where step 6 ends with only <!-- m:long_share -->1.7%<!-- /m --> of the money paid in. That one history carries <!-- m:long_weight -->70%<!-- /m --> of the weight in the average behind step 6's guaranteed amount, where very low endings count most. Without it the gap is <!-- m:long_without -->+0.07<!-- /m --> (<!-- m:long_without_range -->+0.042 to +0.111<!-- /m -->). The registered number stays in the table above.

### Without new money the tables can't be read

The study also ran every case with no new money, as registered. Those numbers are in [results/main.md](results/main.md) and [results/side.md](results/side.md), and they stay there. But they don't tell the steps apart.

**Why.** The measure punishes near-ruin very heavily. If even one history ends with nothing, the guaranteed amount is zero, however good the others are. In history <!-- m:dry_history -->1171<!-- /m --> nearly everything is lost: no step ends with more than <!-- m:dry_share -->0.8%<!-- /m --> of the money paid in, in any of these cases. New money softens such a crash, because part of it is invested later. Without it, that history carries at least <!-- m:dry_weight -->87%<!-- /m --> of the weight in the average behind step 6's guaranteed amount in all <!-- m:dry_count -->23<!-- /m --> cases, and in <!-- m:dry_zero -->21<!-- /m --> of them the guaranteed amount of step 6, step 7 or both is zero.

Step 7 over step 6 at caution level 3, % a year. The last two columns were *looked at after the result*:

<!-- m:dry_table -->
| No new money | Registered gap (95% interval) | Without history 1171 | Without the lowest three |
| --- | --- | --- | --- |
| Rs 10 lakh | +0.00 (-3.05 to +0.00) | -2.24 (-3.22 to -0.38) | -0.47 (-0.68 to -0.29) |
| Rs 50 lakh | -77.04 (-77.07 to +0.04) | -0.19 (-0.36 to +0.15) | +0.05 (-0.20 to +0.27) |
| Rs 1 crore | +3.34 (-0.23 to +3.77) | -0.10 (-0.26 to +0.18) | +0.08 (-0.15 to +0.29) |
<!-- /m -->

Leaving out the worst history, or the worst three, changes the answer completely. A result that depends on so few histories shouldn't be used either way. The registered measure has this weakness and we didn't foresee it.

## The harvest rule changed after the study began

- **What happened.** On 2026-12-28 the main run stopped twice with the same error. 28 of its 100 blocks were finished. The list that records trades was full.
- **Why.** The harvest test compared tax rounded to whole paise with charges that weren't rounded. For a share that had crashed to about 1 paisa, the rounding alone could look like a gain of a fraction of a paisa. So the rule kept selling small parts of the same share, thousands of times in one day. We found this on test histories. That the failed study histories have the same cause is an inference, because we didn't open them.
- **The change.** A harvest now needs a net benefit of more than 2 paise. It applies to steps 5, 6 and 7 alike. The amendment was written before the code was changed.
- **What we had seen.** Nobody had looked at any figure from the run. No table had been written.
- **After the change.** The run started again from the first history. The 28 old blocks are unopened and unused. The number of histories stayed as the pilot had set it, and the pilot itself used the old rule. **This departs from our registered conduct,** which allows only bug fixes after the pilot and asks for the pilot to be run again after one.

The full account, with the options we rejected, is the [last amendment](PREREGISTRATION.md#2026-12-28-a-small-change-to-the-harvest-rule-made-after-the-study-began).

## Limits

- **The prices are made up.** They follow published figures where we found them, and our judgement where we didn't. They passed <!-- m:realism -->10 of 10<!-- /m --> [realism checks](results/realism.md), but that is weak evidence: simple made-up data often passes checks on turbulence, big winners and falls too. The simulation also has a floor of −95% on a day's return, which is met now and then: by <!-- m:floor -->12 of 6,000<!-- /m --> shares over 10 years of test histories.
- **The tax rules are our reading of the law** (Income-tax Act 2025 and Finance Act 2026), applied unchanged to every simulated year. The tax code is tested against hand-worked cases and a second, separately written engine. Those tests show that the code follows our reading. They don't show that the reading is right.
- **The engine has one advantage.** It is told the investor's caution level, which is also the level it is scored at. The simple steps are not told. This mildly favours the engine, and it still only tied.
- **One investor.** A resident individual with Rs 30 lakh of other income, holding shares directly. A mutual fund is generally not taxed on trades inside the fund, so none of this applies to one.
- **Left out:** sectors, company size, mergers, splits, buybacks, trading halts, interest on cash, the risk of being taxed as a trader, and the investor's own time and mistakes, which favours simpler rules. The full list is in [section 12](PREREGISTRATION.md#12-what-the-study-leaves-out).
- **Earlier work.** As of 2026-12-25 we did not find a published study that tests waiting for the 12-month date, or harvesting, after Indian tax, against simple rebalancing rules. Our search may have missed work.

## Run it yourself

Python 3.10. Clone with the tags, because the study refuses to start unless its code is exactly the code at the tag `p3-frozen-2`.

```
python -m venv .venv
.venv/Scripts/activate                       # Windows; on Linux: source .venv/bin/activate
python -m pip install numpy==2.2.6 numba==0.68.1 pytest==9.2.0

python -m pytest                             # the tests
python -m scripts.realism                    # the realism checks again, a few seconds
python -m scripts.readme_numbers --check     # does this README match results/?
python -m scripts.charts                     # draw the three charts again

python -m scripts.study main                 # the full main run: about an hour on a 14-core laptop
python -m scripts.study side                 # the side checks: about 2 hours on a GitHub runner
python -m scripts.post_hoc                   # the looks after the result; needs both runs above
```

- **Windows and Linux differ in the last digits.** In a one-off comparison the trades were identical, but some amounts differ far behind the decimal point. The published files were made on Windows, so CI runs there and compares exactly.
- **CI** runs the tests, repeats the realism checks and one block of 50 test histories, compares both with the committed ones, draws the charts again, and checks this README. It doesn't repeat the study.
- **Where the runs happened.** The main run was done on the author's laptop. The side checks were done on a GitHub runner with [this workflow](.github/workflows/side-checks.yml), after nine test blocks came out byte for byte the same as on the laptop.

| Path | Contents |
|---|---|
| `PREREGISTRATION.md` | The specification, the predictions and all amendments |
| `taxstudy/` | Ledger, tax, costs, simulated prices, the steps, the engine and the measure |
| `scripts/` | The realism checks, pilot, study, looks after the result, README numbers and charts |
| `results/` | Everything published, as the scripts wrote it |
| `docs/img/` | The three charts in this README |
| `tests/` | Hand-worked cases, and plain second versions of the main parts to compare with |

## How it was made

- **AI assistance.** Claude (Anthropic) helped with the research, code and drafts, including this README. Abhinav owns the design decisions and reviews.
- **Self-audit only.** The checks before release were done by the author with AI reviewers. Nobody independent has reviewed the study, and no tax professional has checked the tax rules.
- **No real holdings, orders or broker connection.** No real prices are in this repository. The pre-registration also describes an optional private check on real prices. Its results would never be published, and nothing here depends on it.

Licence: [MIT](LICENSE).
