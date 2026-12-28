# Forecasting hourly traffic at Meridian Bay

[Open the interactive forecast](https://salemmorelli1.github.io/pol-horizon/) · [Repository guide](../README.md) · [Model implementation](../src/pol_horizon/models/seasonal.py)

## The question

How likely is each sector to reach its hourly capacity, and how much of the region's total traffic will it carry? A count is the number of movements in one sector during one UTC hour. Multiple movements may come from the same source. A regional total counts movements across sectors.

Port Meridian at 08:00 UTC on December 21 is a worked example. The fitted model expects 46.53 movements. Its central 90% predictive interval runs from 35 to 58, and it assigns a 76.094% probability to at least 42 movements. The estimated share is 32.525%. The map rounds the displayed count to 47. The CSV preserves more precision.

## Synthetic history

The [generator](../src/pol_horizon/ingestion/counts.py) starts at 00:00 UTC on Monday, August 3, 2026. Seed 2026 produces 20 weeks × 168 hours × 14 sectors = 47,040 counts. Each sector has a base rate, peak time and illustrative capacity. The Poisson rates combine two daily harmonics with weekday effects and a quieter overnight period for aviation. The fitted model sees counts and times only.

The synthetic forecast spans December 21–23, 2026. An hour label gives the start of the interval. Hour +1 immediately follows the last observed hour. The dashboard replays this fixed scenario on every visit.

## Estimation

Maritime and aviation have distinct models. For each of the 168 weekly time slots $h$ and seven sectors $s$, define $S_{hs}$ as the sum of the observed counts, and $n_h$ as the number of complete observations for that slot. A complete observation includes every sector in a domain. A missing count excludes that hour from the domain, while an explicit zero contributes a full hour of exposure.

We estimate a prior rate $m_{hs}$ from the **same UTC hour on the other six days of the week**. We exclude the slot itself. If no other weekday has data for that hour, the fallback uses all other slots. With $S^*_{hs}$ and $n^*_h$ denoting these pooled counts and exposures, the small floor keeps the prior proper even for all-zero histories.

$$
m_{hs}=\frac{S^*_{hs}+0.5}{n^*_h+0.5}
$$

A strength $k=3$ gives the prior the weight of three observations. The Gamma distribution uses the shape–rate convention. Conditional on the pooled prior, the likelihood and posterior are

$$
Y_{hs}\mid\lambda_{hs}\sim\operatorname{Poisson}(\lambda_{hs}),\qquad
\lambda_{hs}\mid D\sim\operatorname{Gamma}(\alpha_{hs},\beta_h)
$$

$$
\alpha_{hs}=S_{hs}+k m_{hs},\qquad \beta_h=n_h+k .
$$

For the next count, integrating out the rate gives a negative binomial distribution with SciPy shape $\alpha_{hs}$ and success probability $\beta_h/(\beta_h+1)$. Its mean is $\alpha_{hs}/\beta_h$. For integer capacity $C_s$, the probability of interest is $P(Y_{hs}\geq C_s)$, evaluated using the survival function at $C_s-1$. The band uses the 5th and 95th predictive percentiles. It describes a future count, including Poisson sampling variation.

The seven posterior rates share a common rate parameter. Under conditional independence their sum is Gamma with shape $\sum_s\alpha_{hs}$ and rate $\beta_h$. This gives a regional predictive interval directly. Adding sector interval endpoints would produce the wrong regional quantiles.

The normalized rates follow a Dirichlet distribution with parameters $(\alpha_{h1},\ldots,\alpha_{h7})$. The displayed mean share is $\alpha_{hs}/\sum_j\alpha_{hj}$. A share describes relative traffic intensity. The color on the map represents a separate probability of reaching capacity.

## Chronological evaluation

The [benchmark](../src/pol_horizon/evaluation/benchmark.py) reserves the final 336 hours for a rolling evaluation. It issues five forecasts beginning December 7, 10, 13, 16 and 19. The first four cover 72 hours each and the last covers 48 hours. At each boundary it refits the pooled prior and posterior using only earlier observations. Outcomes from a completed block become available for the next fit. The final dashboard forecast uses all 20 weeks.

The comparison repeats the count observed exactly 168 hours earlier. Both methods score only sector-hours with complete observations at the forecasted hour and at the baseline hour. In the demo all 2,352 sector-hours per domain qualify.

| Measure | Maritime | Aviation |
| --- | ---: | ---: |
| Mean absolute error in movements per hour | 3.180 | 3.553 |
| Previous-week mean absolute error | 4.409 | 4.854 |
| Coverage of the central 90% interval | 92.942% | 91.327% |
| Fraction of counts reaching capacity | 8.333% | 9.056% |
| Brier score | 0.04791 | 0.04980 |
| Expected calibration error | 0.00841 | 0.00669 |

The Brier score averages the squared difference between forecast probability and the binary event of reaching capacity. Expected calibration error weights each bin's absolute probability gap by its sample share. Bins have width 0.1, include their lower edge and include 1 in the last bin. The interactive report shows the number of cases in each occupied bin. Sparse bins can have large sampling errors. A low pooled value can hide poor performance in a single sector.

## Limits

- This generator favors recurring weekly patterns. The table measures replay performance on one synthetic seed. It gives no estimate of accuracy on real traffic.
- The model assumes stable seasonality and conditional independence. A disruption affecting several sectors at once can make the regional interval too narrow. The fitted prior is treated as fixed.
- These are pointwise intervals for one hour. They do not provide 90% simultaneous coverage for a three-day path. Discrete quantiles can produce coverage above 90%.
- Missing observations can be informative. Check the complete-hour and missing-hour totals before interpreting a local replay.
- H3 provides hexagonal geometry in an arbitrary reference frame. The coast, labels and thresholds are fictional. The values have no navigational use.
