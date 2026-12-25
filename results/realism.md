# Realism checks

200 histories of the main settings, seeds 2,000,001 to 2,000,200, made by `scripts/realism.py`. The limits were registered before any price was simulated.

| Check | Pass if | Found | Result |
|---|---|---|---|
| Daily market returns don't predict the next day | average autocorrelation between −0.05 and 0.05 | -0.005 | pass |
| Big days cluster | autocorrelation of absolute market returns above 0.05 at 1 day; lower but positive at 20 | 0.207 at 1 day, 0.098 at 20 | pass |
| Extreme days | median tail index of single-share daily returns between 2 and 5 | 3.22 | pass |
| Longer periods look calmer | monthly excess kurtosis below daily, for the market and for single shares | market 2.28 against 7.97; shares 2.89 against 10.96 | pass |
| Falls raise volatility | market return and next-day squared return negatively correlated | -0.063 | pass |
| Market volatility | average between 18% and 26% | 21.6% | pass |
| Moving together | average pairwise correlation between 0.20 and 0.35 | 0.243 | pass |
| Moving together more in turbulence | correlation in the most volatile fifth of months above the overall average | 0.448 against 0.243 | pass |
| A few big winners | median 10-year share return below the average; fewer than half of shares beat the market | median 23%, average 224%; 28.7% beat the market | pass |
| Settings recovered | average return and failure rate within 3 standard errors of their settings | return 14.19% against 13.40% (+1.3 standard errors); failures 0.58% against 0.50% a year (+2.4) | pass |

**10 of 10 passed.**
