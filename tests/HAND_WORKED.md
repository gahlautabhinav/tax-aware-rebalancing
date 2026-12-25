# Hand-worked tax cases

Worked out from section 4 of `PREREGISTRATION.md` before the tax engine was written. Amounts in rupees. "Other" is the investor's other taxable income. Every total is multiplied by 1.04 for cess at the end.

Slab tax on Rs 30,00,000: 20,000 + 40,000 + 60,000 + 80,000 + 1,00,000 + 30% x 6,00,000 = **4,80,000**. With cess: **4,99,200**.

| # | Case | Working | Total tax | Caused by the portfolio |
|---|---|---|---|---|
| 1 | Other 30 L | above | 4,99,200 | 0 |
| 2 | + long-term gain 24,08,318 | (24,08,318 − 1,25,000) x 12.5% = 2,85,414.75. Sum 7,65,414.75. Income 54,08,318, so x 1.10 = 8,41,956.225. Relief limit 7,14,375 + 4,08,318, not reached | 8,75,634.47 | **3,76,434.47** |
| 2b | same, no surcharge | 7,65,414.75 x 1.04 | 7,96,031.34 | **2,96,831.34**, so surcharge is 79,603.13 |
| 3 | + long-term gain 20,20,000 | 18,95,000 x 12.5% = 2,36,875. Sum 7,16,875, x 1.10 = 7,88,562.50. Tax at exactly 50 L: 4,80,000 + 18,75,000 x 12.5% = 7,14,375. Plus excess 20,000 = 7,34,375, which is lower | 7,63,750 | **2,64,550** |
| 4a | + long-term gain 70,00,000 (income exactly 1 crore) | 68,75,000 x 12.5% = 8,59,375. Sum 13,39,375 x 1.10 = 14,73,312.50 | 15,32,245 | **10,33,045** |
| 4b | + long-term gain 70,10,000 | Sum 13,40,625 x 1.15 = 15,41,718.75. Limit 14,73,312.50 + 10,000 = 14,83,312.50, which is lower | 15,42,645 | **10,43,445** |
| 4c | + long-term gain 90,00,000 | 88,75,000 x 12.5% = 11,09,375. Sum 15,89,375 x 1.15 = 18,27,781.25. Limit 34,73,312.50, not reached | 19,00,892.50 | **14,01,692.50** |
| 4d | + long-term gain 69,90,000 (just below 1 crore) | 68,65,000 x 12.5% = 8,58,125. Sum 13,38,125 x 1.10 = 14,71,937.50 | 15,30,815 | **10,31,615** |
| 5a | + short-term 15,00,000, long-term 5,50,000 | 3,00,000 + 53,125 + 4,80,000 = 8,33,125 x 1.10 = 9,16,437.50. Remove 50,000 of long-term: 8,26,875 + 50,000 = 8,76,875, which is lower | 9,11,950 | **4,12,750** |
| 5b | + short-term 20,20,000, long-term 10,000 | 4,04,000 + 0 + 4,80,000 = 8,84,000 x 1.10 = 9,72,400. Remove 10,000 long-term, then 20,000 short-term: 8,80,000 + 30,000 = 9,10,000, which is lower | 9,46,400 | **4,47,200** |
| 6 | + dividends 50,000 | 30% x 50,000 = 15,000 | 5,14,800 | **15,600** |
| 7 | + short-term 23,750 | 20% x 23,750 = 4,750 | 5,04,140 | **4,940** |
| 8 | + long-term 23,750 with the limit already used | 12.5% x 23,750 = 2,968.75 | | **3,087.50** more |

## Losses (other 30 L)

| # | Case | Working | Portfolio tax | Carried forward |
|---|---|---|---|---|
| 9 | Short gain 1,00,000, short loss 1,50,000, long gain 3,00,000 | short: 0, with 50,000 loss left. Long: 2,50,000 − 1,25,000 = 1,25,000 x 12.5% = 15,625 | 16,250 | none |
| 10 | Short gain 1,00,000, long loss 40,000 | the long loss can't touch it: 20,000 | 20,800 | long 40,000 |
| 11 | Long gain 1,20,000, short loss 50,000 | 70,000 is inside the limit, and so was 1,20,000. The loss is wasted | 0 | none |
| 12 | Long gain 50,000, long loss 30,000, short loss 40,000 | long loss first: 20,000 left, then 20,000 of the short loss | 0 | short 20,000 |
| 13 | Short gain 50,000, short loss 50,000 from year 1 | year 9 is the 8th year after: used. Year 10: expired, 10,000 x 1.04 | year 9: 0; year 10: 10,400 | none |
| 14 | Short gain 25,000, short losses 20,000 (year 1) and 30,000 (year 2), in year 3 | oldest first: 20,000, then 5,000 | 0 | short 25,000 of year 2 |
| 15 | Long gain 1,25,000, long loss 30,000 from year 1 | the old loss comes off before the limit and is wasted | 0 | none |

| 23 | Short gain 50,000, short loss 30,000 this year and 40,000 from year 1, in year 2 | this year's 30,000 first, then 20,000 of the old one | 0 | short 20,000 of year 1 |
| 24 | Long gain 40,000, short loss 30,000 (year 1), long loss 30,000 (year 2), in year 3 | the older one first, though it is short-term: 30,000, then 10,000 | 0 | long 20,000 of year 2 |
| 25 | Long gain 40,000, short loss 30,000 and long loss 30,000, both year 1, in year 2 | long loss first: 30,000, then 10,000 | 0 | short 20,000 of year 1 |

## Low income (other 2 L)

| # | Case | Working | Portfolio tax |
|---|---|---|---|
| 16 | Dividends 50,000, short 1,00,000, long 2,00,000 | slab income 2,50,000 leaves 1,50,000 of exemption: 1,00,000 on short, 50,000 on long. Long 1,50,000 − 1,25,000 = 25,000 x 12.5% = 3,125 | 3,250 |
| 17 | Dividends 4,00,000, short 1,00,000 | slab tax 5% x 2,00,000 = 10,000, removed by the rebate (income 7 L). Short 20,000, no rebate | 20,800 |
| 18 | Dividends 4,00,000, long 8,00,000 | income 14 L. Slab 10,000 + 6,75,000 x 12.5% = 94,375. Excess over 12 L is 2,00,000, more than the tax, so no rebate | 98,150 |
| 19 | Dividends 4,00,000, long 6,05,000 | income 12,05,000. Slab 10,000 + 4,80,000 x 12.5% = 70,000. That is 65,000 more than the 5,000 excess, but the rebate can't exceed slab tax: 10,000. Tax 60,000 | 62,400 |

## Cases 20 to 22: worked by an independent reviewer

Worked from the pre-registration alone, before running the engine. All matched.

| # | Case | Working | Total tax | Portfolio tax |
|---|---|---|---|---|
| 20 | Year 5, other 30 L. Short gain 12,00,000, short loss 2,00,000, long gain 18,00,000, long loss 1,00,000, dividends 60,000. Carried: short 1,50,000 (year 2), long 80,000 (year 4) | short 8,50,000: 1,70,000. Long 16,20,000 − 1,25,000: 1,86,875. Slab on 30,60,000: 4,98,000. Sum 8,54,875 x 1.10 = 9,40,362.50 | 9,77,977 | **4,78,777** (3,89,870 without surcharge) |
| 21 | Other 30 L. Short gain 5,00,000, long gain 65,40,000, dividends 40,000 | 4,92,000 + 1,00,000 + 8,01,875 = 13,93,875 x 1.15 = 16,02,956.25. Limit 13,83,875 x 1.10 + 80,000 = 16,02,262.50, which is lower | 16,66,353 | **11,67,153** |
| 22 | Other 2 L. Dividends 90,000, short gain 70,000, long gain 3,10,000, long loss 15,000 | spare exemption 1,10,000: short to 0, long 2,95,000 − 40,000 = 2,55,000. 1,30,000 x 12.5% = 16,250 | 16,900 | **16,900** |

**26. Rounding:** a short-term gain of 3 paise is taxed 0.6 x 1.04 = 0.624 paise, which rounds to 1. A gain of 2 paise is taxed 0.416, which rounds to 0.

## Ledger (252 trading days in a year; day 0 is the first day)

| # | Case | Working |
|---|---|---|
| A | Bought on day 100 | day 352 is the anniversary: short-term. Day 353: long-term |
| B | Buy 10 for 1,000 (day 0), 10 for 1,500 (day 50), 5 for 1,000 (day 100). Sell 14 for 2,800 on day 300 | first 10: 2,000 − 1,000 = 1,000 long-term. Next 4: 800 − 600 = 200, held 250 days, short-term. Left: 6 costing 900 and 5 costing 1,000 |
| C | 3 units for 100.00, sold one at a time | costs 33.33, 33.33, 33.34: nothing lost |
| E | 2 units costing 30.20. Selling one nets −5.00, because charges exceed its price | loss 15.10 + 5.00 = 20.10 |
| D | Three single units, sold together for 100.00 | proceeds 33.33, 33.33, 33.34 |

# Costs and prices (P2)

Worked out from sections 5 and 7 of `PREREGISTRATION.md` before the code.

## Costs

Per Rs 1,00,000 traded: STT 100. Exchange 3.0699, SEBI 0.10, GST 18% x 3.1699 = 0.570582, half-spread 50. Stamp duty 15, on purchases only. Depository charge 20, on sales only.

| # | Case | Working | STT | Other charges |
|---|---|---|---|---|
| 27 | Buy 1,00,000, volatility 0 | 15 + 3.0699 + 0.10 + 0.570582 + 50 | 100 | **68.74** |
| 28 | Sell 1,00,000, volatility 0 | 3.0699 + 0.10 + 0.570582 + 50 + 20 | 100 | **73.74** |
| 29 | Sell and rebuy, without the 20 | 168.74 + 153.74 = 322.48, the "about Rs 322" in section 5 | | |
| 30 | Buy 1,00,000, daily volatility 2% | impact: 2% x sqrt(1,00,000 / 200 crore) = 2% x 0.00707107 = 0.0141421%, so 14.1421 more | 100 | **82.88** |
| 31 | Sell 2 crore, daily volatility 2% | impact: 2% x sqrt(0.01) = 0.2%, so 40,000. Rest: 200 x 53.740482 + 20 = 10,768.0964 | 20,000 | **50,768.10** |

## Prices

| # | Case | Working |
|---|---|---|
| 32 | No volatility, no failures | price grows 1.134 / 1.013 = 1.119447 a year, so 100.00 becomes 111.9447 after 252 days. With the 1.3% dividend reinvested: 1.119447 x 1.013 = 1.134 |
| 33 | No volatility, failure 0.5% a year | the daily chance h satisfies (1 − h)^252 = 0.995. A survivor grows 1.119447 / 0.995 = 1.125073 a year, so the average over survivors and failures is still 1.119447 |
| 34 | Compound growth of the market | 1.134 x exp(−0.22² / 2) = 1.1069, close to the 11% it was derived from. Spreading 13.4% as 13.4%/252 a day would give 1.1434 a year instead |
| 35 | Volatility at beta 1 | own part: sqrt(0.44² − 0.22²) = 38.1%. Correlation 0.22² / 0.44² = 0.25. With 35%: 0.22² / 0.35² = 0.395 |
| 36 | Winners keep rising by 0.5% a month, 5 shares | ranked worst to best, extra return per month: −0.25%, −0.125%, 0, +0.125%, +0.25%. One twenty-first of that each day. The sum is zero |
