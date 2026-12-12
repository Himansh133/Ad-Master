# AdYield mathematical model

A founder wants to know whether ₹600 spent on a search deserves review. The answer depends on the business's allowable cost per trial, the number of mature clicks and what the report actually measures. The [C++20 extension](core/metrics.cpp) computes those quantities from supplied totals. The [blueprint](AdYield-Founder-and-Engineering-Blueprint.md) defines the import and review workflow.

## Run the worked example

Use a Python 3.10+ virtual environment with development headers and a C++20 compiler. From the project root run `python -m pip install ./core`, then `python -m unittest discover -s core/tests`.

```python
from adyield_core import plan, metrics, binary_evidence, allocate

rupee = 1_000_000
goal = plan(1000 * rupee, "0.80", 3, 400 * rupee, "0.10")
assert goal["paid_ceiling_micros"] == "2000000000"
target = int(goal["trial_target_micros"])
assert target == 200 * rupee

row = metrics(600 * rupee, 60, 1200, "0")
assert row["cpc_micros"] == 10 * rupee
assert row["cpa_micros"] is None
evidence = binary_evidence(600 * rupee, 60, 0, target, binary_verified=True)
assert abs(evidence["p_zero_at_target"] - 0.0460698) < 1e-7

result = allocate(5000, 500, {"brand": 1000, "design": 1500},
                  {"brand": [(1000, "0.004")],
                   "design": [(1000, "0.008"), (1000, "0.002")]})
assert result == ({"brand": 2000, "design": 2500}, 0, 500)
```

The illustration assumes 1,200 impressions and independent verified trial outcomes. The allocation example uses a separate hypothetical portfolio in whole rupees.

## 1. Measurement contract

Group by account, currency, goal and scope. Sum counts and spend before dividing. A daily row is mature if its account-local date is at most the audit date minus the configured lag in calendar days. Keep recent activity separate and check it for conflicting conversions before review. Missing observations remain unknown. The caller must check completeness and tracking before passing totals.

Money and counts enter the extension as nonnegative signed 64-bit integers. One currency unit equals one million micros. Pass rates and credited actions as decimal strings for reproducibility. The metrics and planner support up to 64 characters and decimal exponents from −64 through 64. Their C++ bindings use Python's exact Fraction arithmetic. Round for display only, except for the two explicit planner floors below.

## 2. Derive an affordable target

For monthly net revenue per customer $P$, gross margin $g$, payback months $m$ and other acquisition cost per customer $K$, gross profit over the window is $Pgm$ under stable monthly revenue and margin. To recover acquisition costs within that window, ad cost plus $K$ must fit within gross profit.

$$
A = \max(0,\lfloor Pgm-K\rfloor), \qquad T=\lfloor A q\rfloor
$$

Here $q$ is the mature trial-to-paid fraction for the same cohort. Each trial yields $q$ expected customers, so its allowable spend is $Aq$. Floors apply to micros. Require $P>0$, $0<m\le120$ and $g,q\in[0,1]$. The example gives ₹2,400 gross profit, ₹2,000 ad allowance and ₹200 per trial.

`plan` returns integer strings. No positive allowance yields a zero ceiling, a missing target and a reason. Missing $q$ also leaves the target unset. A known zero target cannot be used as a positive goal.

## 3. Describe the observed cohort

Let $S$ be spend, $N$ clicks, $I$ impressions, $Y$ attributed action credit and $R$ linked revenue in the same currency and period. The function `metrics(S, N, I, Y, R)` returns exact ratios and a reasons dictionary.

| Output | Formula | Interpretation |
|---|---|---|
| ctr | $N/I$ | Clicks per impression |
| cpc_micros | $S/N$ | Spend per click |
| cvr | $Y/N$ | Action credit per click, possibly above one |
| cpa_micros | $S/Y$ | Spend per credited action |
| roas | $R/S$ | Revenue per unit of ad spend |

A zero denominator yields None with the corresponding reason. Omitted revenue leaves ROAS unknown. For example, 1.5 credited actions on 3 clicks yield a CVR of 0.5. Fractional attribution alone says nothing about how many distinct clicks converted.

## 4. Evaluate zero successes

Only set `binary_verified=True` for mature, independently verified clicks with at most one success each. For $N>0$ and stable click cost $c=S/N$, the expected acquisition cost at success probability $p$ is $c/p$. Solving for the target gives $p_* = c/T$. If $p_*>1$, even perfect conversion cannot attain the target at the observed CPC.

For zero observed successes, independence gives

$$
P(X=0\mid p_*,N) = (1-p_*)^N = \exp(N\log(1-p_*)).
$$

The implementation uses log1p for small probabilities and handles $p_*=1$ directly. Zero spend, zero clicks, positive successes or unverified data suppress this diagnostic. At ₹10 per click and ₹200 per trial the required rate is 5%. Five misses have probability 77.38%, while 60 misses have probability 4.61%. The latter passes the blueprint's illustrative 5% review threshold.

This probability describes the observation under the target assumption. It cannot establish that a query is irrelevant. Repeated testing, correlated clicks and shifting auction conditions weaken the interpretation. Use held-out accounts and control multiple comparisons before treating bulk flags as formal tests.

### Posterior mean

For verified outcomes with $x$ successes, multiply a Beta(1,19) prior by the binomial likelihood $p^x(1-p)^{N-x}$. The posterior is Beta$(1+x,19+N-x)$ with mean $(1+x)/(20+N)$. The prior contributes 20 pseudo-clicks at 5%. It is an illustrative assumption that needs calibration. With zero successes in 60 clicks the posterior mean is 1.25%. This estimates a conversion rate. The 4.61% figure above answers a different question. No clicks yields no estimate.

## 5. Allocate a bounded budget

The [allocator](core/allocator.cpp) receives cap $B$, reserve $R_b$, floors $L_i$ and ordered blocks with capacities $u_{ij}$ and marginal returns $s_{ij}$. Use one consistent integer budget unit. Each slope measures expected incremental outcomes per unit.

$$
\max_z \sum_{i,j} s_{ij}z_{ij}
\quad\text{subject to}\quad
\sum_i L_i+\sum_{i,j}z_{ij}\le B-R_b,
\qquad 0\le z_{ij}\le u_{ij}.
$$

Fund floors first. Slopes are finite, nonnegative and nonincreasing within each campaign. Moving a unit from a lower slope to an available higher slope improves the objective by their difference. This exchange argument justifies descending order for independent curves with a single shared cap. Equal slopes use campaign ID then input order. Locked campaigns have no blocks. Zero-return capacity may remain unused. Infeasible floors raise ValueError.

In the example, ₹2,000 is available after reserve and floors. The first ₹1,000 goes to design at 0.008 and the next ₹1,000 to brand at 0.004. The assumed incremental return is 12 outcomes above the floors. Historical lift remains unmeasured.

## 6. Local review decisions

The [CSV audit](README.md) groups daily facts by campaign, ad group and normalized query. The C++ threshold function evaluates summed mature spend $S$, action credit $Y$ and target $T$. Unknown mature credit, unverified tracking, unknown event semantics, protected phrases and conflicting campaign totals suppress affected findings.

| Condition | Result |
|---|---|
| $Y=0$ and $S\ge T$ with an explicitly unrelated phrase and no missing or positive recent credit | Review an exact exclusion. Ambiguous original spellings and unsafe CSV cells stay inspection-only. |
| $Y=0$ and $S\ge 3T$ | Inspect spend. |
| $Y\ge 3$ and $2S\ge 3TY$ | Inspect high CPA. Cross multiplication preserves fractional credit at the boundary. |

Multiple reasons count spend once. The binary diagnostic can explain an existing finding. It cannot independently generate an exclusion. Coverage divides visible mature spend by mature campaign totals when comparable totals are supplied for every observed campaign-day. The CLI cannot verify account identity or filters from the canonical columns.

## 7. Remaining validation and implementation

| Stage | Acceptance condition |
|---|---|
| Persistent review | Store decisions per account and recheck approvals against the latest imported evidence. |
| Cohort economics | Compute paid CAC only with matched first payments. Check attribution coverage and align spend dates before reporting payback. |
| Response curves | Use comparable mature weeks with genuine spend variation. Fit diminishing returns only inside supported ranges. Keep the baseline on sparse data or shared constraints. |
| Forecast evaluation | Hold out later weeks, compare with unchanged allocation and resample whole weeks jointly across campaigns. Report uncertainty and validate lift with a controlled experiment. |

The Python CLI prepares canonical reports for the extension. Curve fitting and live budget changes remain outside the local workflow.
