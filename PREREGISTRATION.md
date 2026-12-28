# Pre-registration

Registered 2026-12-26 under the git tag `preregistration`, before any ledger, tax, simulation or rule code exists. Changes after the tag are made only as dated entries under "Amendments".

This is a study on simulated prices. It is not tax or investment advice.

## 1. Question

For an Indian resident holding shares directly, does deciding each rebalancing trade by weighing tax, charges and risk beat good simple habits, after everything is paid?

- **Main comparison:** step 7 (full engine) against step 6 (all the simple habits together), in the main case at caution level 3.
- "The simple habits win" and "it makes no real difference" are acceptable results.
- The main case is reported whatever the side checks show. No line, setting or rule is chosen after seeing results.

As of 2026-12-25 we did not find a published study that tests waiting for the 12-month date, or harvesting, after Indian tax, against simple rebalancing rules. Our search may have missed work.

**What was looked at before writing this:** published papers, tax law, and real prices for data quality only. A private script already existed that downloads Yahoo Finance prices for about 40 large NSE shares and checks dates, gaps and splits. Seven of them were compared with raw NSE prices. The script and the prices are not in this repository. No rebalancing rule has been run on real or simulated prices. The rupee sizes in sections 7 and 8 use constant growth and a hand calculation of the tax formula.

## 2. Investor

| Item | Main case | Also reported |
|---|---|---|
| Starting amount | Rs 10 lakh | Rs 50 lakh, Rs 1 crore |
| New money | 1% of the starting amount at each monthly check | none, always shown side by side |
| Period | 10 years | side checks |
| Shares | 20, equal targets of 5% | side checks |
| Caution level | 3 (constant relative risk aversion) | 2 and 5 |
| Tax status | resident individual, new regime, other taxable income Rs 30 lakh a year after the standard deduction | low-income side check |

Over 10 years, 1% a month adds 120% of the starting amount. It could hide the other habits, which is why "no new money" is always shown beside it.

## 3. Calendar

- A simulated year has 12 months of 21 trading days. Year 1 starts on 1 April (trading day 1 of April). A tax year runs April to March.
- **Day 1:** the starting amount is invested equally.
- **Monthly check:** trading day 11 of every month except March and April. New money arrives on the check day.
- **April check:** day 11 in year 1, then one trading day later each year (day 12, 13, ... 20), starting again at day 11 in year 11. Shares the yearly rule buys one April are then long-term by the next. The exception is year 11, when shares bought at the year-10 check are still short-term.
- **March check:** in year 1 it is on trading day 1, and it moves 2 trading days later each year: day 1, 3, 5, ... 19 in years 1 to 10. It replaces the mid-month check for every step, so all steps get new money on the same days.
  - Why: shares sold on day *k* are rebought on day *k*+1 and become long-term on day *k*+2 a year later. The next March check is on day *k*+2, so the same shares can be harvested every year.
  - **When March runs out (20-year case):** year 11 starts again at day 1. Shares bought or rebought at the year-10 March check are still short-term then. They miss that one harvest and rejoin in year 12.
- **Tax for the year is paid on trading day 21 of March.** The latest harvest is day 19 and the latest rebuy is day 20, so payment always comes after both.
- **Last day:** trading day 21 of March of the final year. Everything is sold, then that year's tax is paid.
- No rule is told the end date. So steps 5 to 7 may harvest on day 19 of the last March and sell everything on day 21, paying charges for no benefit. We accept this small cost rather than give rules a hint.

## 4. Tax

Today's law only, for every simulated year: Income-tax Act 2025 and Finance Act 2026. Thresholds stay fixed in rupees for the whole period.

- **Short-term:** held 12 months or less, 20%. **Long-term:** sold after the 12-month anniversary, 12.5% above Rs 1,25,000 a year. A sale exactly on the anniversary is short-term.
- **Which shares are sold:** oldest first.
- **Losses:** a short-term loss reduces short-term gains first, then long-term gains. A long-term loss reduces only long-term gains. This year's losses are used first, then losses carried forward (oldest first, up to 8 years, returns assumed filed on time). Only then does the Rs 1,25,000 limit apply. *The order is our reading of the law; we found no official statement of it.*
- **Dividends:** taxed at slab rates.
- **Slabs (new regime):** nil to Rs 4 lakh, then 5%, 10%, 15%, 20%, 25% for each further Rs 4 lakh, and 30% above Rs 24 lakh.
- **Surcharge** on income tax, by total income including dividends and gains: 10% above Rs 50 lakh, 15% above Rs 1 crore. The higher rate applies only when income **excluding** dividends and share gains passes Rs 2 crore, which never happens here.
- **Marginal relief** at Rs 50 lakh and Rs 1 crore: tax plus surcharge cannot exceed the tax and surcharge on an income of exactly that threshold, plus the income above it. To find the tax at the threshold, long-term gains are removed first, then short-term gains, then dividends (*our reading*).
- **Cess:** 4% on tax plus surcharge.
- **Tax caused by the portfolio** = the investor's total tax with the portfolio minus total tax on the other income alone. It therefore includes any surcharge the portfolio causes on the salary's tax.
- **STT is not deductible.** Other purchase charges are added to cost and other sale charges are deducted (*our reading; no official list found*).
- **Same-day trades:** a share is never bought and sold on the same day, because that would be treated as intraday. All of a check's decisions are made first. Any purchase of a share being sold that day moves to the next trading day.

**Paying it.** At each sale or dividend, the extra tax it causes for the year is held back in cash from its own proceeds, earning nothing. On trading day 21 of March the year's tax is paid from that cash. Anything left over, for example because a harvested loss cut the bill, is invested at the April check. If cash is ever short, the shortfall is carried without interest to the April check, where new money covers it first and then a sale of the share furthest above target. Real advance-tax dates are simplified.

## 5. Costs

| Charge | Value | Basis |
|---|---|---|
| STT | 0.1% on purchases and on sales | official |
| Stamp duty | 0.015% on purchases | official |
| Exchange fee | Rs 3.0699 per Rs 1 lakh, each side | official, from 2026-03-01 |
| SEBI fee | Rs 10 per crore, each side | official |
| GST | 18% on exchange and SEBI fees | broker rate on NSE's page |
| Brokerage | zero | judgement (discount broker) |
| Depository charge | Rs 20 per share name per sale day | judgement |
| Half-spread | 0.05% each side | judgement |
| Price impact | the share's own daily volatility over the last 252 trading days x square root of (order / Rs 200 crore of daily trading), each side | form from Tóth et al. (2011); multiplier of 1 and Rs 200 crore are judgement |

Without impact and the depository charge, selling and rebuying Rs 1 lakh costs about Rs 322.

The same impact formula is used for decisions and for the charge actually paid.

Only whole shares are traded, rounded down. Every share starts at Rs 100 (judgement). Leftover cash buys one share at a time of the lowest-weight share it can afford, and the rest waits for the next check.

## 6. The steps

Each step keeps the ones before it unless stated. "Target" is an equal share of the companies still alive: 5% with 20. The lines are multiples of the target, so they work for any number of shares.

"Weight" is a share's value divided by all shares plus investable cash. Cash held back for tax is excluded. "Lowest first" means raising the lowest-weight shares together until the money is used.

| Step | Rule |
|---|---|
| 0. Never | New money and dividends are split equally. Never sells. |
| 1. Yearly | As step 0, and at each April check from year 2, every share is brought back to target. |
| 2. Bands | Replaces the yearly date. At each check, a share above **1.4 x target (7%)** is sold down to target. The proceeds go to the lowest first. A low share never triggers a sale. |
| 3. New money first | New money and dividends go to the lowest first. The 7% line is tested after that. |
| 4. Wait | When selling, stop at the first purchase that is short-term and in gain. Nothing is remembered between checks: each check tests the 7% line afresh, and only a share above it then is sold down to target, stopping at the same point. **Cap:** if a share is above **3 x target (15%)**, sell down to 15% at once, whatever the tax. |
| 5. Harvest losses | At the March check, harvest losses using the test below. |
| 6. Use the yearly limit | At the March check, harvest losses and gains together using the test below. |
| 7. Full engine | Replaces the 7% line **and** step 4's rule of stopping at short-term gains with the calculation below, so it may choose to pay short-term tax. Keeps new money first, the 15% cap and the March harvest exactly as in step 6. |

**Order at every check, for every step:** (1) new money and dividends are placed, (2) sales forced by the 15% cap, (3) sales from the yearly review, the 7% line or the engine, (4) in March, harvesting on what remains, (5) proceeds of (2) and (3) go to the lowest first. In (5), a harvested share counts at its value before the harvest, and the cash set aside to rebuy it is not investable.

Steps 6 and 7 therefore differ only in how they decide on sales in (3). That is the thing being tested.

### Harvest test (steps 5, 6 and 7)
Harvesting means selling and rebuying the same rupee amount, less charges, on the next trading day. A candidate is any whole number of one share's units, counted from its oldest purchase, so it may cover several purchases and part of the last. For each share, take the quantity with the highest net benefit:

> net benefit = this year's tax before minus after (whole year recalculated) + 13% x net gain realised − 13% x carried-forward loss used up − charges both ways − 0.78% of the value rebought

- A loss counts as a negative gain, so the second term charges for the tax that comes back later.
- The 0.78% is the cost of restarting the 12 months: 7.8 points of extra tax on an assumed 10% rise. It is charged in full even on shares that are already short-term, which lose less. This is a simplification, and it makes harvesting slightly rarer.
- A harvested loss that can't be used this year gets no credit. So losses are never harvested just to carry them forward. This is intended.
- Take the share with the highest net benefit, recalculate, and repeat until none is positive. A share may be chosen again: it continues from its oldest unit not yet harvested, and charges are recalculated on its combined sale that day. Step 5 looks only at quantities with a net loss.

### Engine calculation (step 7)
Take each share above target, largest excess first, once each per check. Sales already decided at this check, by the cap or for an earlier share, count as made. The choices are to sell 25%, 50%, 75% or 100% of its excess, now or at one of the next 12 checks, or not to sell.

**Looking ahead.** Prices are assumed flat. The investor's own planned new money arrives at each of the next 12 checks (zero in the no-new-money case) and goes to other shares, because this one is above target. So at each later check the portfolio is larger by that payment, and the share's **excess**, its value minus target x portfolio, is smaller. The excess can't go below zero. Dividends, future tax and future charges are left out of the projected portfolio.

A choice to sell a fraction at a later check means that fraction of the excess **left by then**. The cost of each choice is the sum of:

1. **Tax on the sale:** the extra tax for the tax year it falls in, recalculated in full. A sale this year counts this year's gains, losses and dividends so far. For a sale next year, this year is closed as it stands, including sales already planned for it. Next year then starts with a new Rs 1.25 lakh limit, all unused losses including this year's, and only the other income. Purchases age, so one that is short-term now may be long-term by the sale.
2. **Tax on the excess still left at the 12th check ahead:** 13% of its net gain (zero if it is a net loss). It is made up of the next-oldest purchases after those sold.
3. **Charges:** sale charges on the amount sold and on the excess still left at the 12th check, plus purchase charges on the proceeds of the chosen sale. Each sale includes the Rs 20. The purchase is costed as one order, using the sold share's volatility.
4. **Risk:** 12 monthly terms, added up: one for today's check, after any sale today, and one for each of the next 11 checks, after any sale then. The 12th check ahead has no term. Each term is ½ x caution level x *s*² x portfolio x (excess / portfolio)² / 12.

Tax on a sale *m* checks ahead is divided by 1.10^(*m*/12), with *m* = 0 for a sale now and *m* = 12 for item 2. The March payment date is ignored here. Charges and risk are not discounted. If the cheapest choice is to sell now, sell that amount. Otherwise do nothing until the next check. Ties go to selling less, then to selling later.

**Sharing the yearly limit:** if a share's cheapest choice is a later sale, that sale, gain or loss, goes into that tax year's full calculation for every share worked out after it at this check. Plans are thrown away and redone at every check.

**Why new money is counted.** Take a Rs 10.5 lakh portfolio of 20 shares, with Rs 10,000 arriving a month. One share is worth Rs 80,000 and was bought in one purchase for Rs 50,000, so it is Rs 27,500 over target. Everything is long-term, and the yearly limits are already used. Costs over the next 12 months (*s* = 38%, before price impact):

| Choice | Ignoring new money | Counting new money |
|---|---|---|
| Don't sell | Rs 1,437 | **Rs 1,127** |
| Sell half now | **Rs 1,424** | Rs 1,135 |
| Sell all the excess now | Rs 1,449 | Rs 1,449 |

New money shrinks the excess from Rs 27,500 to Rs 21,500 without a sale. An engine that ignored it would sell Rs 13,750 too soon.

- *s*² is the yearly variance of the share's daily return minus the average return of the other shares, over the **last 252 trading days**. Companies that have failed are left out of that average for the whole window.
- The engine sees only past prices, its own purchases, the investor's planned monthly payment, the tax rules and the costs. It isn't told the simulation's settings, the failure rate, the return tilts or the end date.
- It is rerun at caution levels 2, 3 and 5, and each run is scored at its own level. Steps 0 to 6 don't use caution, so they are only rescored.

## 7. Simulated prices

Every rule runs on the same price paths. The market and each share have their own random streams, set by the history's seed and the share's number. So side checks reuse the same draws, and runs with more shares or years extend the same paths.

Each share's daily simple return = its drift + beta x the market's move + its own move. Both moves average zero, and all shocks are scaled to a variance of 1 before volatility is applied. Beta is drawn from a normal distribution.

| Setting | Main value | Basis |
|---|---|---|
| Market total return | 11% a year compound, 13.4% arithmetic | derived: 6.6% real, 1953-2022 (Dimson, Marsh, Staunton 2023, Table 1, p.16) plus the 4% inflation target |
| Dividend yield, inside the total | 1.3% a year, paid at the August check | 1.28% on 31 Dec 2025 (Incwert 2026, p.11); payment date is judgement |
| Market volatility | 22% a year | derived: Nifty daily 1.386%, 2008-2021 (F1000Research 11:1098 v2) |
| Market volatility clustering (GJR-GARCH) | alpha 0, gamma 0.19, beta 0.874 | same paper, Table 5; alpha rounded from −0.001 |
| Market shocks | Student-t, 7 degrees of freedom | derived from US estimates of 6 to 7 (Zivot) |
| Single-share volatility | 44% a year at beta 1 | judgement: follows from correlation 0.25. Cross-check: 32% to 76% across fifths of large Indian firms, middle 48% (IIMA W.P. 2014-07-01, Table 6) |
| Average correlation | 0.25 | judgement, near 0.22 for 1996-2006 (Pan and Sinha, arXiv 0704.0773) |
| Own-move clustering (GARCH) | alpha 0.09, beta 0.87 | derived from one US share (Zivot, Table 4) |
| Own-move shocks | Student-t, 4 degrees of freedom | judgement |
| Beta | mean 1, spread (SD) 0.25, fixed per share | judgement |
| Expected return | the same for every share, whatever its beta | judgement |
| Past prices predicting future ones | none | judgement: a neutral baseline, **not** a claim about real shares |
| Failure | 0.5% a year per share, from day 1 | **assumption** |
| Loss on failure | 100% in one day, from the normal price | **assumption**, harsher than published figures |

- **Failures and average return:** surviving shares drift up by the failure rate, so the average return stays 13.4%. Changing the failure rate changes risk, not the average.
- **Dividends:** the price drift is lower by the dividend yield. The payment is 1.3% of the price on the check day.
- **Failed company:** its value goes to zero, targets are spread over the survivors, and the loss cannot reduce tax in the main case.
- **History:** three years of prices are created before day 1, after 1,000 discarded days. No company fails in that time.
- A single day's return is floored at −95%.

### Realism checks
Run on 200 separate histories of the main settings **before any rule is run**. Published as pass or fail.

| Check | Pass if |
|---|---|
| Daily market returns don't predict the next day | average autocorrelation between −0.05 and 0.05 |
| Big days cluster | autocorrelation of absolute market returns is above 0.05 at 1 day, and lower but positive at 20 days |
| Extreme days | median tail index of single-share daily returns between 2 and 5 (Hill estimator, largest 5% of absolute returns over 10 years) |
| Longer periods look calmer | monthly excess kurtosis below daily |
| Falls raise volatility | market return and next-day squared return are negatively correlated |
| Market volatility | average between 18% and 26% |
| Moving together | average pairwise correlation between 0.20 and 0.35 |
| Moving together more in turbulence | correlation in the most volatile fifth of months is above the overall average |
| A few big winners | the median 10-year share return is below the average, and fewer than half of shares beat the market |
| Settings recovered | average return and failure rate within 3 standard errors of their settings |

The first five follow Cont (2001). The last-but-one follows Bessembinder et al. (2023) in direction only. The numerical limits are our judgement. A failed check is fixed only if it is a coding error. Otherwise it is reported as failed. Settings are never changed to suit a rule or to match Yahoo prices.

## 8. Measure and verdict

**Main measure.** For each step, take final wealth after every share is sold and all tax is paid. Find the guaranteed amount an investor at that caution level would accept instead of the uncertain outcome: (average of *W*^(1 − *c*))^(1/(1 − *c*)), where *W* is final wealth and *c* the caution level. Convert it to % a year: the constant yearly return at which the same payments, on the same dates, grow to that amount. The **gap** is step 7 minus step 6, in % a year.

**Shown beside it:** average and median final wealth, wealth just before the final sale (after tax already owed), the worst 5% of outcomes, yearly volatility, largest single-share weight, tax and charges paid, and number of trades.

**Verdict.** The whole 95% interval must sit inside one band:

| Gap, % a year | Verdict |
|---|---|
| 0.25 or more | **Win:** the engine is worth it |
| 0.10 or more, below 0.25 | **Small gain:** probably not worth the effort |
| above −0.10, below 0.10 | **Tie** |
| −0.10 or less | **Loss** |
| interval crosses a line | **Unclear**, naming the bands it touches |

These lines are our judgement. In the main case, at 10% growth, 0.25% a year is about Rs 86,000 of Rs 46 lakh, and 0.10% is about Rs 34,000. With no new money they are about Rs 60,000 and Rs 24,000 of Rs 26 lakh. A true gap sitting close to a line will probably come out "unclear", however many histories we run.

**One advantage to disclose:** the engine is given the caution level it is scored at. The 7% line isn't matched to any caution level. This mildly favours step 7, and the README will say so.

With simulated prices, enough histories make any gap "significant". So the verdict depends on size, and no p-values are reported.

**Interval.** Resample whole histories, keeping all steps of a history together, 2,000 times. Use the 2.5th and 97.5th percentiles.

**Number of histories (N).** Fixed by this rule:
1. Run 1,000 pilot histories with their own seeds.
2. The pilot prints **only** the standard error of the main gap, from the same 2,000 resamples. It never prints the gap, its sign or any step's result.
3. N = 1,000 x (1.96 x standard error / 0.04)², rounded up to the next 1,000, at least 5,000 and at most 50,000. Aiming for ±0.04 leaves room to land inside ±0.05.
4. N is committed before the first study history is run.
5. If the interval is still wider than ±0.05, it is reported as it is. No histories are added.

**Main run:** all three portfolio sizes, with and without new money, at all three caution levels, on all N histories. It is never cut, however long it takes.

**Side checks** use the first 5,000 study histories. One fallback is fixed now: if all side checks together are expected to take more than 10 hours, they all use the first 2,000 instead. This is decided once, before N is committed, from timings on test seeds only, and recorded in the same commit as N. There is no further cut.

**Seeds.** Study: 1 upward. Pilot: from 1,000,001. Realism checks: from 2,000,001. Tests and debugging: from 3,000,001. Study seeds are not used before N is committed. **Before N is committed, no script may print, plot or save a wealth, return or gap comparison between steps, on any seed.** Tests check single decisions, taxes and balances.

**What the verdict covers.** It is about *this* engine. The README may say that this engine beat, tied with or lost to the simple habits. It may not say that no engine could do better.

Only the main comparison gets a verdict. Every other comparison uses the same bands as a description.

## 9. Side checks

Each changes **one** setting from the main case. All steps are run at Rs 10 lakh, with and without new money. None can replace the main result.

| Setting | Main | Side checks |
|---|---|---|
| Years | 10 | 5; 20 |
| Shares | 20 | 10; 30 |
| Single-share volatility | 44% | 35% (correlation about 0.40) |
| Winners keep rising | none | 0.5% a month; 1.0% a month |
| Past losers catch up | none | 0.5% a month |
| Failure rate | 0.5% a year | 0; 1.2% |
| Loss on a failed company | can't reduce tax | can, in that year and 8 more |
| Sell line (steps 2 to 6) | 1.4 x target (7%) | 1.2 x (6%); 1.8 x (9%) |
| Sell down to (steps 2 to 6) | target | the 7% line |
| Waiting cap (steps 4 to 7) | 3 x target (15%) | 2 x (10%); 4 x (20%) |
| Surcharge | on | off |
| Other taxable income | Rs 30 lakh | Rs 2 lakh, which leaves Rs 2 lakh of basic exemption unused |

- **Winners keep rising:** shares are ranked monthly on their last 6 months. The best is expected to beat the worst by the stated gap over the next month, with the others evenly spaced and the average unchanged. 1.0% rounds the 0.99% found for the 200 most traded shares (a GitHub replication, not peer reviewed); 0.5% is half of it.
- **Past losers catch up:** the same, ranked on the last 36 months, with the worst favoured. The gap is about half of 35.7% over 36 months (Dhankar and Maheshwari 2014, Table 3).
- **Low income:** gains and dividends can use the spare exemption. The slab-tax rebate up to Rs 12 lakh of income applies to slab tax only, never to share gains.
- **Surcharge** is also switched off at Rs 50 lakh and Rs 1 crore, to show how much of each result comes from it. By hand, at 10% growth, it takes about Rs 80,000 at the final sale in the main case for a portfolio that realises no gains until the end, close to the 0.25% win line. Harvesting along the way should reduce it. With no new money it is zero at that growth rate.

## 10. Predictions

Drafted by Claude, reviewed and confirmed by Abhinav on 2026-12-26, before any code. Each is the gap to the step before it, in % a year, at caution level 3 with new money.

| Comparison | Rs 10 lakh (main) | Band | Why |
|---|---|---|---|
| 1 over 0 | +0.20 | small gain | less money stuck in one share, partly paid for in tax |
| 2 over 1 | 0.00 | tie | fewer trades, but more short-term tax |
| 3 over 2 | +0.05 | tie | avoids some sales |
| 4 over 3 | +0.05 | tie | most tax avoided was small at this size |
| 5 over 4 | 0.00 | tie | waiting leaves few short-term gains to offset |
| 6 over 5 | +0.35 | win | Rs 1.25 lakh a year is large next to this portfolio, and it lowers the surcharge at the end |
| **7 over 6** | **+0.03** | **tie** | the simple habits already avoid most of the tax |

- **Confidence in a tie for the main comparison: 70%.**
- **Size:** step 6 over step 5 shrinks to about +0.10 at Rs 50 lakh and +0.05 at Rs 1 crore. Step 7 over step 6 stays a tie at both.
- **No new money:** step 3 adds almost nothing, because only dividends are left to place.
- **Winners keep rising (1.0%):** step 0 gains on every other step. **Losers catch up:** the reverse.

## 11. Settings that are only our judgement

- **Investor:** portfolio sizes, 1% new money, 10 years, 20 shares and Rs 30 lakh of other income.
- **Calendar:** check days, the 2-day March shift and 1-day April shift, whole shares, and idle cash earning nothing.
- **Prices:** market alpha set to 0, the −95% floor, single-share volatility and correlation, spread of beta, equal expected returns, no prediction from past prices, own-move shocks, failure rate, 100% loss, no separate jumps, no extra rise in correlation during crashes, Rs 100 starting price, August dividends.
- **Costs:** zero brokerage, depository charge, half-spread, impact multiplier and daily trading value.
- **Rules:** the 7% line, the 15% cap and all their test values; the assumed 10% rise and 10% discount rate; 13% as the later tax; the order at each check, the one-share-at-a-time harvest search, the engine's cost formula and its view of new money, 25% selling amounts, 12-month horizon and 252-day window.
- **Verdict:** the 10-hour limit and 2,000-history fallback for side checks, the 0.10% and 0.25% lines, the caution levels, the ±0.05% precision, the limits on N and the realism limits.
- **Side checks:** halving the momentum and reversal gaps, even spacing between shares, and every low and high value except 1.2% failures (derived from Indian listed companies, 2002-2012) and 1.0% momentum.
- **Readings of the law:** the order of losses and the limit, what is removed first for marginal relief, deductible charges, no tax relief for a failed company, and the intraday treatment of same-day trades.

## 12. What the study leaves out

- **Better engines.** Only one engine is tested. It weighs one share at a time over 12 months, assumes flat prices, and ignores the harvest that follows. A tie or a loss would not show that every engine ties or loses.

- Changes in tax law or thresholds over the years. Fixed rupee thresholds matter more as portfolios grow.
- Evidence that Indian winners have tended to keep rising, except in the side checks. The evidence is mixed: one Indian study also finds six-month winners falling back over the next one to five years.
- Company warning signs. A real failing share usually falls for months, so a real investor might sell or harvest it on the way down.
- Sectors, company size, mergers, demergers, splits, bonuses, rights issues, buybacks and takeovers.
- Price limits, trading halts, missed orders and days when a share can't be sold.
- Interest on cash, real advance-tax dates, TDS on dividends, and any interest or penalty.
- Shares held in several demat accounts, other gains or losses, and family members' accounts.
- The risk that the tax office treats frequent trading as business income, or challenges harvesting under anti-avoidance rules.
- The investor's own time and mistakes, which favour simpler rules.

## 13. Private check

Yahoo Finance prices for about 40 large NSE shares, from 2011, on Abhinav's laptop. It runs only after the tag. Prices and results are never committed or published. It misses many failed companies, so it can flatter rules that never sell. It cannot change anything in this document, and the study is complete without it.

## 14. Conduct

- **Order after the tag:** ledger and tax engine, then price simulation and realism checks, then the steps, then the pilot, then N, then one study run.
- **Code freeze:** the commit used is recorded before the pilot. After that, only bugs may be fixed.
- **A bug is code that departs from this document.** If the document itself is unclear, the reading is fixed in a dated amendment before the pilot. After the pilot, an unclear point keeps the reading already in the code.
- **Bugs found after the pilot:** fixed and listed under Amendments, then the pilot, N and the study are all rerun. If study results already existed, both sets are reported.
- Every number in the README is produced by a script in the repo, and CI fails if one drifts.
- Predictions that turn out wrong are reported as wrong.
- **AI assistance:** Claude helped with research, code and drafts. Abhinav owns the design decisions and reviews.

## 15. Sources

- Income-tax Act 2025, sections 66, 67, 72, 108, 109, 111, 156, 196, 198 and 202: [gazette](https://egazette.gov.in/WriteReadData/2025/265620.pdf)
- Finance Act 2026, First Schedule, surcharge and marginal relief: [gazette](https://egazette.gov.in/WriteReadData/2026/271439.pdf), pp. 86-88
- Dimson, Marsh, Staunton, Global Investment Returns Yearbook 2023, summary edition: [copy](https://d1e00ek4ebabms.cloudfront.net/production/uploaded-files/CS%20YB%20summary%20edition%202023-963909e8-472f-47a6-afdf-486f352af84d.pdf)
- Nifty volatility models: [F1000Research 11:1098 v2](https://f1000research.com/articles/11-1098/v2)
- Zivot, Practical issues in the analysis of GARCH models: [author's copy](https://faculty.washington.edu/ezivot/research/practicalgarchfinal.pdf)
- Agarwalla, Jacob, Varma, Vasudevan, Betting Against Beta in the Indian Market: [IIMA W.P. 2014-07-01](https://iima.ac.in/sites/default/files/rnpfiles/5848695332014-07-01.pdf)
- Agarwalla, Jacob, Varma, Four factor model in Indian equities market (failure counts): [IIMA W.P. 2013-09-05](https://www.iima.ac.in/sites/default/files/rnpfiles/1970004922013-09-05.pdf)
- Pan and Sinha: [arXiv 0704.0773](https://arxiv.org/pdf/0704.0773)
- Incwert, India equity risk premium, January 2026: [report](https://incwert.com/wp-content/uploads/2026/02/Assessment-of-India-ERP_Jan-2026-and-onwards.pdf)
- Cont (2001), Empirical properties of asset returns: [copy](http://finance.martinsewell.com/stylized-facts/distribution/Cont2001.pdf)
- Bessembinder, Chen, Choi, Wei (2023): [working paper](https://r.jordan.im/download/investing/bessembinder2023.pdf)
- Dhankar and Maheshwari (2014): [paper](https://www.publishingindia.com/storage/PDFBrochures/2192.pdf)
- Momentum replication, India: [repository](https://github.com/pramodathani/Research-Paper-Jegadeesh-Titman-Momentum-India)
- Tóth et al. (2011), Anomalous price impact: [arXiv 1105.1694](https://arxiv.org/pdf/1105.1694), equation 1: multiplier "of order unity"

## Amendments

### 2026-12-26: readings fixed while building the tax engine (P1)

Items 1, 2 and 4 settle points the text did not cover. Item 3 adds a little to section 9. No step, setting or verdict band changes, and nothing had been simulated.

1. **Losses of the same year competing for long-term gains:** the long-term loss is used first, because a short-term loss has more uses later. The law sets no order.
2. **Unused basic exemption (low-income side check only):** dividends and other income use the exemption first. What is left is taken off short-term gains, then long-term gains, once in total. The Rs 1,25,000 limit applies to the long-term gains that remain. Sections 196(2) and 198(3) don't say how to share it when both kinds of gain are present.
3. **Rebate just above Rs 12 lakh of income (low-income side check only):** section 9 mentions the rebate only up to Rs 12 lakh. The Act also gives relief just above it, in section 156(2)(b), so that is applied. The rebate never exceeds slab tax, as section 156(3) says. It can't move a result: this investor pays slab tax only once dividends pass Rs 2 lakh a year, which needs a portfolio of about Rs 1.5 crore.
4. **Rounding:** tax is calculated exactly and rounded once to the nearest paisa, not to the nearest Rs 10 as on a real return.

### 2026-12-26: readings fixed while building prices, costs and realism checks (P2)

Written before any of the 200 realism histories was simulated. No setting, limit or step changes.

**Prices**
1. **Average return:** 13.4% is the expected growth over a whole year, so a day's share is 1.134^(1/252) − 1. This gives the market about 10.7% compound, close to the 11% it was derived from. Prices grow at 1.134 / 1.013 a year, so that with the 1.3% dividend the total is 13.4%.
2. **Rs 100** is each share's price on day 1. The price doesn't drop on the dividend day.
3. **Failures** can happen from day 2, so a share is never bought and lost on the same day. The upward drift that makes up for failures starts on day 2 too.
4. **Winners and losers side checks:** shares still alive are ranked on the evening before each month, and the extra return is spread evenly over the month's 21 days. It starts in the first study month, because failures and rules start then as well.

**Costs**

5. STT is rounded to the nearest paisa. The other charges are added up and rounded once.

**Realism checks.** All use the 2,520 study days, except that items 10 and 11 start from the price on day 1, so they use 2,519 returns. "Average" means over the 200 histories.

6. **Market returns** are those of the simulated market itself, not of the 20 shares.
7. **Single-share statistics** (extreme days, calmer periods, correlations) use shares that didn't fail during the 10 years. Failures are independent of returns, so this doesn't pick out calmer shares. The other checks include failed shares.
8. **Longer periods look calmer** must hold both for the market and for single shares.
9. **Turbulence:** months are ranked within each history by the market's daily volatility in that month. The top fifth is 24 of 120 months.
10. **A few big winners:** share and market returns both leave out dividends, and a failed share counts as −100%.
11. **Settings recovered:** the average return is the mean daily return over all shares still alive, counting a failure as −100%, turned into a yearly figure with the dividend added. Its standard error comes from the spread between histories. The failure rate is failures divided by the days at risk.

### 2026-12-26: readings fixed while building the steps and the engine (P3)

Written before the pilot, and before any comparison between steps was computed. No setting, step or verdict band changes.

**Every check**
1. **Decisions use the check day's closing prices**, and trades happen at them. Prices are rounded to paise, never below 1 paisa.
2. **Placing money** is first planned in rupees and counts at face value in weights. Units are bought at the end of the check, so the day's purchases of a share are one order. Idle cash from earlier checks is placed together with the new money.
3. **Leftover cash** can't buy a share sold that day. On the next trading day, whatever the delayed purchases leave over is used the same way, together with any idle cash.
4. **Selling:** the largest holding goes first, and the portfolio's value is recalculated after each sale. Units sold are rounded down. A part of a share's sale pays the charges it adds to that share's sales of the day.
5. **Dividends** are paid on the units held before that day's purchases.
6. **Volatility** (for price impact and for *s*²) is the sample figure over 252 daily returns, up to and including today's. It uses simulated prices before they are rounded to paise.

**Tax cash**

7. Cash held back is not released before 21 March, even if a later loss cuts the bill. It can't be more than the sale or dividend brought in. The bill is paid from it first and then from other cash. Anything still unpaid waits for April.

**Failures**

8. A failure is booked on the next day the step trades or pays tax, always in the same tax year. Money waiting to buy a failed company goes back to cash. In the side check where the loss counts, it is short-term or long-term by the date of the failure.

**Waiting and harvesting**

9. **"In gain"** (step 4) compares today's price with the purchase cost, before sale charges.
10. **Harvest test:** the value rebought is the sale value less sale charges. Its purchase charges use today's volatility and come on top of any money already meant for that share, including new money placed at the same check, because it is all bought as one order the next day. The real rebuy is also smaller by any tax held back.

**Engine**

11. **Gains are measured before sale charges**, as in the registered example. A real sale is still taxed on the gain after charges.
12. Amounts are in whole units, rounded down. An excess of less than one unit at the 12th check costs nothing.
13. Each sale in the calculation is charged as an order of its own, at today's volatility. Checks beyond the last year follow the same calendar, so the engine can't tell that the end is near. Its purchase of other shares is charged on the full amount sold.

**Estimates and April**

14. Charges estimated inside the harvest test and the engine are not rounded to paise. Charges really paid are.
15. If tax is still owed in April after the new money, the largest holding is sold a few units at a time until it is covered. Each sale first holds back its own tax. No test run has needed this.

### 2026-12-27: readings fixed while building the measurement, before the pilot (P3)

Written before any wealth was compared between steps. No setting, step or verdict band changes.

**Final wealth and % a year**

1. **Final wealth** is all cash after the final sale and that year's tax, less any tax still unpaid, and never below zero. If any history ends with nothing, the guaranteed amount is zero.
2. **Time** is counted in trading days from close to close, 252 to a year. The starting amount grows from day 1 to the last day, and each payment of new money from its check day to the last day.

**Interval, verdict and N**

3. **Resampling:** 2,000 draws with replacement, each of as many histories as were run. The random generator is started from 4,000,001, so every comparison made on the same number of histories uses the same draws. In each draw the guaranteed amount, the % a year and the gap are worked out again. Percentiles are interpolated linearly.
4. **Verdict:** each end of the interval is rounded to 6 decimals of a % a year before it is compared with the lines. This only removes computer rounding error.
5. **Standard error of the main gap:** the standard deviation (dividing by 1,999) of the 2,000 resampled gaps, rounded to 6 decimals. N is worked out from that rounded figure.
6. **The pilot** runs steps 6 and 7 only: Rs 10 lakh, with new money, caution level 3.
7. **Other comparisons:** each step against the step before it, scored at the same caution level, in every case that is run. Their bands are descriptions.
8. **No early look:** results are worked out only once all histories of a run are finished.

**Shown beside it.** Each is worked out for every history. All but the median and the worst 5% are then averaged over histories.

9. **Wealth just before the final sale:** shares at the last day's closing prices, plus all cash, less tax still unpaid and less this year's tax on gains and dividends already received. The charges and tax of the final sale are not taken off.
10. **Worst 5%:** the average final wealth of the 5% of histories that end lowest, their number rounded up.
11. **Yearly volatility:** the standard deviation of daily returns x sqrt(252), from day 1 to the last day, before the final sale. It divides by the number of returns less one. Each day's wealth is measured as in item 9. New money is taken off on the day it arrives, so it doesn't count as a return. A return is left out if the day before ended with nothing. Where a failed company's loss counts, the tax it saves appears on the day the failure is booked (item 8 of the entry before this one).
12. **Largest single-share weight:** the highest weight of any company at any day's close, before the final sale. Weight is as defined in section 6, so cash held back for tax is left out. Cash waiting to be spent the next day is included.
13. **Tax and charges paid** are totals over the whole period, final sale included. Charges are STT plus all other charges, price impact included.
14. **Number of trades:** all buying of one share on one day is one trade, and so is all selling. Day 1 and the final sale count.

**Side checks**

15. They run at caution level 3 only, because each changes one setting from the main case.
16. **The 10-hour limit** is elapsed time for all side checks together with two workers on the author's laptop, including measuring, saving and making the tables.

**Judging the predictions**

17. The predictions in section 10 are compared with the measured gaps, without intervals. "Step 0 gains on every other step" means that each other step's lead over step 0, in % a year, is smaller than in the main case. "The reverse" means it is larger. "Step 3 adds almost nothing" means its gap lies in the tie band.

### 2026-12-28: a small change to the harvest rule, made after the study began

**This changes a registered rule after the main run had started.** It was made because the run could not finish, and before anyone had looked at any figure from it.

**What happened.** The code was frozen at tag `p3-frozen`, the pilot gave N = 5,000, and the main run was started on 2026-12-28. It stopped twice with the error "the log is full". 28 of its 100 blocks of 50 histories were finished and saved. No table was written, the side checks were not started, and nobody has looked at any figure in those blocks.

**The cause,** found on test seeds only. The harvest test compares this year's tax, which is rounded to whole paise, with charges that are not rounded. When a share has fallen to about 1 paisa, selling a hundred or so units, worth about a rupee, can look 0.9 paise better than doing nothing, only because of that rounding. The rule repeats until nothing looks better, so it sells the same share thousands of times in one day. Example: test seed 3,220,473, Rs 50 lakh with new money. The list of a run's trades has room for 16,064 entries in the main case. Ordinary test runs of the steps that harvest need fewer than 2,000, and of any step fewer than 3,000. The study histories that failed have not been examined, so that they have the same cause is an inference.

**Options considered.** The figures below come from one-off checks on test seeds, made before the change was approved unless stated. Their scripts are not in this repository.

- **A longer list,** with no change to any rule. Rejected: in three test runs the endless selling still had about 69,000 to 423,000 sales to go, roughly 0.3 to 1.9 hours each.
- **A smallest net benefit for a harvest.** Chosen, at 2 paise. On 480 ordinary test runs it changed 4, by at most 0.00016% of final wealth. A second check of 480 other runs, made after the change, found 14, by at most 0.0005%. A limit of Rs 1 was also tried. It changed 22, one of them by 1.9%, so it was rejected.

**The change**

1. **Harvest test (section 6):** a harvest is made only if its net benefit is **more than 2 paise**. "Repeat until none is positive" becomes "repeat until none is more than 2 paise". It applies to steps 5, 6 and 7 alike. Nothing else in the test changes, and the list of trades keeps its size, so any other endless selling would still stop the run with an error.
2. **N stays 5,000,** and so do the 5,000 histories of the side checks. The pilot is not run again and `results/pilot.json` is not changed. The pilot used the rule as it was before.
3. **What may run:** the study accepts the code fingerprint of that pilot, `12f7058ef5801ecc`, by name. Its own code must be exactly the code at a new tag, `p3-frozen-2`, which is made only after this change has been checked.
4. **The main run starts again from its first history.** The 28 old blocks are kept unopened and are not used for any result.

**Checked after the change,** on test seeds: 1,353 histories in which a share falls to 5 paise or less, across every main and side setting, 47,556 runs. No list was full. The fullest was 5,379 entries of 32,064, in the 20-year case. The slowest run took 111 seconds, for one search over about 1.6 billion units of a share at 1 paisa.

The same check met one run that needed the April sale for unpaid tax, which item 15 of the P3 entry on steps said no test run had needed. It repaid a Rs 20 charge by selling a share at 1 paisa 103 times, and then ended. That rule is unchanged.

No other step, setting, seed or verdict band changes.
