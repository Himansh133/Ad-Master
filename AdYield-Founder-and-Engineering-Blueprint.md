# AdYield | Founder and engineering blueprint

**Build the first version around one weekly decision.** A SaaS founder uploads a Google Search report and asks, “Which searches deserve a closer look before I spend another ₹5,000?” AdYield returns a short review queue. Each entry shows the query, its cost, the conversion being counted, how much time it had to convert, and the action the founder can take.

A founder who sees “invoice software careers” beside ₹600 in spend can inspect the evidence, approve an exact-match exclusion for one ad group, and download it for manual entry. A founder who sees “free trial invoicing software” beside four signups can leave it running. Those two decisions are the first demo.

**Document scope.** This is a product specification and implementation guide for a proposed startup, dated 29 November 2026. It includes a runnable Python reference engine, sample inputs and expected results, PostgreSQL DDL, HTTP contracts, and release tests. Prices, thresholds, forecasts, and pilot targets below are design choices to validate. No customer results are assumed.

## Contents

1. [Customer, economics and validation](#1-customer-economics-and-validation)
2. [Releases and user experience](#2-releases-and-user-experience)
3. [Metrics and a worked audit](#3-metrics-and-a-worked-audit)
4. [Architecture and repository](#4-architecture-and-repository)
5. [Import contract and data quality](#5-import-contract-and-data-quality)
6. [Decision rules and statistical models](#6-decision-rules-and-statistical-models)
7. [Runnable audit engine](#7-runnable-audit-engine)
8. [PostgreSQL schema](#8-postgresql-schema)
9. [HTTP API](#9-http-api)
10. [Workers and external integrations](#10-workers-and-external-integrations)
11. [Budget simulator and evaluation](#11-budget-simulator-and-evaluation)
12. [Operations, privacy and costs](#12-operations-privacy-and-costs)
13. [Build tickets, tests and release gates](#13-build-tickets-tests-and-release-gates)
14. [Technical references](#14-technical-references)

## 1. Customer, economics and validation

**Buyer and user.** Start with an owner-operated B2B SaaS business running Google Search for one product, in one currency, with one person reviewing ads weekly. An initial recruiting hypothesis is $500–$5,000 equivalent monthly search spend. Recruit by recent behavior: the founder bought search traffic in the last month, can export a report, and can name the business event that matters. Tiny accounts may have enough data for an intent review and too little for a performance verdict.

| Question | Working answer | Cheapest way to test it |
|---|---|---|
| What triggers a purchase? | The founder sees trials coming in but cannot explain where the budget went. | Ask them to walk through their last actual campaign decision and show the report they used. |
| What do they use today? | Google’s search terms report, a spreadsheet, a freelancer, or no regular review. | Time the same review in their current workflow and in AdYield. |
| Why return? | New queries appear, conversions arrive late, and reviewed changes need follow-up. | Send a second audit two weeks later and measure whether they review it. |
| What is defensible? | A history of which recommendations this business accepted, why it rejected others, and what happened afterward. | Check whether prior decisions reduce repeated false alarms in the next audit. |
| How does it make money? | A free sample audit, then a flat monitoring subscription per ad account. Try $29 and $59/month in interviews; show prices in the buyer’s currency. | Ask for a paid second audit or a specific purchase commitment. Record the objection verbatim. |

**First ten interviews.** Ask what they spent last month, which event they optimized toward, how they found their last irrelevant query, who can make an exclusion, and what evidence they need before changing a campaign. Ask permission for a redacted export. Deliver three manual audits with the same columns the software will show. Label each finding with the operator’s judgement and reason. Compare the top five with the founder’s independent review before showing your own ranking.

**Pilot decision.** Example go/no-go gate: of ten qualified interviews, at least five share an export, three complete a manual review, and two pay for a second review or agree to a dated paid pilot. These are proposed gates for deciding where to spend development time. If founders cannot export usable data, prioritize onboarding. If they review once and never return, test a one-off audit product before building subscriptions.

**Distribution and unit economics.** Offer a sample audit through founder communities and search consultants who already run small accounts. A consented, anonymized example is the landing page demo. Track qualified visitor → sample run → own upload → first reviewed recommendation → second report → paid workspace → renewal. At $29 revenue, $3 infrastructure and $10 variable human support per active workspace per month, contribution is $16 before acquisition, fees and overhead. A $64 acquisition cost then takes four months to recover under those assumptions. Measure support minutes and actual hosting cost in the pilot.

## 2. Releases and user experience

| Release | Customer can finish this workflow | Evidence required to ship |
|---|---|---|
| **A · CSV audit** | Set one goal, import daily search terms and optional campaign totals, review ranked evidence, mark a decision, export accepted exact negatives. | Two independent users can complete it from an empty workspace; spend reconciles on a known fixture. |
| **B · Monitoring and paid outcomes** | Connect Google for scheduled read access, receive a weekly report, optionally link first payments from Stripe at campaign level, subscribe through hosted checkout. | Duplicate and delayed events reconcile; billing and attribution are isolated; tenant and disconnect tests pass. |
| **C · What-if planning** | Compare a proposed campaign allocation with the current plan, inspect uncertainty, lock campaigns and record a controlled experiment. | Historical evaluation beats or matches a simple baseline on specified metrics; show an insufficient-evidence state on sparse accounts. |

**Start a workspace.** Use managed sign-in. On first visit, offer “Try sample data” and “Audit my account.” Sample mode uses an isolated demo workspace or in-memory fixture. For a real account collect product, ideal customer, account time zone, currency, target event, target cost, typical conversion lag, and protected terms such as the brand or a valuable “free trial” phrase. Preview the exact label the report will use, such as “Cost per trial signup.”

| Screen | Required controls and output | Edge state |
|---|---|---|
| Goal setup | Manual target or payback calculator; goal unit, assumptions, protected phrases, maturity window, save version | Missing trial-to-paid rate keeps the trial target unset until entered manually. |
| Import | Export instructions, report dates, file slots, column mapper, sample rows, validation count, retry | A period-only export offers instructions to add the Day segment. Mixed currencies and ambiguous numeric formats require correction. |
| Audit overview | Account, date range, as-of date, goal, mature cost, event count, coverage, spend under review, top five actions | Hidden queries, tracking uncertainty, and recent rows each get a separate count or explanation. |
| Finding detail | Query and scope, exact figures, rule version, evidence dates, reason, possible downside, proposed action | Zero conversions with short history reads “Waiting for more data.” A user can still flag a genuine business mismatch manually in their ad account. |
| Review and export | Accept, dismiss with reason, undo before export, download scoped rows; record manual application date | Accepted, exported and applied are different states. Explain how to undo an exclusion in Google Ads. |
| History and settings | Prior audit versions, source files’ expiry, goal history; B adds connections, sync health, billing and email preference | Revoked authorization shows the last successful sync and one reconnect action. |
| Scenario (C) | Monthly cap, current allocation, campaign locks, output ranges, assumptions, reserve and baseline | Infeasible constraints list the conflicting locks or floors; sparse data retains current allocation. |

**Report language.** “₹600 spent on one query you may want to exclude. It received 60 clicks and zero trial signups in the mature period. Review [invoice software careers] for the Design ad group.” Always show what event was counted, what share of spend you could inspect, and which campaign/ad group the action affects. Exporting a file is a local decision aid; the founder applies the change in their ad account.

## 3. Metrics and a worked audit

See the [mathematical model](mathematical.md) for the C++20 planner, performance metrics, binary evidence and allocation examples.

Use integer **micros** for currency internally. One rupee or dollar is 1,000,000 micros. Store source currency separately. Present money with the currency’s display precision. Use decimal arithmetic at ingestion and round at presentation. Use decimal strings for micros and fractional counts in JSON so JavaScript preserves precision. Rates are fractions internally; the UI formats percentages. A zero denominator produces `null` with a reason.

| Metric | Exact definition and interpretation |
|---|---|
| CPC / CTR | Spend ÷ clicks; clicks ÷ impressions. Aggregate the component counts first. |
| Platform CPA / CVR | Spend ÷ attributed credit for the selected action; action credit ÷ clicks. A platform conversion can carry fractional credit. The label names the action. |
| Ad-only paid CAC | Eligible campaign spend ÷ distinct, linked, first-time paying customers from the same mature acquisition cohort. Display match coverage and attribution policy. |
| Fully loaded CAC | All attributable acquisition costs, including sales and labor, ÷ new customers. Requires those additional costs. |
| Gross-margin payback | CAC ÷ monthly gross profit per customer. Monthly gross profit = net monthly revenue per customer × gross margin. |
| Ad CAC ceiling | Monthly gross profit × target payback months − other acquisition cost per customer. A nonpositive result yields “no positive ad allowance.” |
| Target trial CPA | Ad CAC ceiling × mature trial-to-paid probability. Use the same cohort and trial definition. |
| Approximate gross-profit LTV | Monthly gross profit ÷ monthly customer churn, assuming constant churn and ARPA, no expansion and sufficiently stable cohorts. If churn is zero/unknown, omit and use payback. |
| Visible spend coverage | Visible search-term cost ÷ independent campaign cost with identical dates, network, campaign filters and currency. Missing denominator → unknown. Over 100% beyond rounding → scope mismatch. |
| Spend under review | Sum distinct mature term-row costs supporting actionable findings in one audit. Count an overlapping rule hit once. Savings require follow-up measurement. |

**Worked fixture.** An invoicing SaaS charges ₹1,000 per month, has an 80% gross margin, wants three-month payback and spends ₹400 per acquired customer outside ads. Its paid ad-CAC ceiling is ₹2,000. If 10% of mature trials become paying customers, its trial CPA target is ₹200. A ₹600 search-term cost is three times that target. There is no need to infer any paying customers from this particular report.

One campaign, one ad group, one currency, one selected action. Audit as of 29 November 2026, with a 14-calendar-day maturity setting. Include dates on or before 15 November. For the statistical example only, the fixture has independently verified click-level binary trial outcomes; a normal Google action-credit export uses the descriptive path.

| Click date | Actual search | Clicks | Cost | Trial signups |
|---|---|---:|---:|---:|
| 1 Nov | invoice software careers | 60 | ₹600 | 0 |
| 1 Nov | free trial invoicing software | 40 | ₹400 | 4 |
| 1 Nov | designer invoice app | 100 | ₹1,000 | 10 |
| 26 Nov | invoice app jobs | 8 | ₹80 | 0 |

The independent campaign total for 1 November is ₹2,500, 250 clicks and 16 trial signups. On 26 November it is ₹100, 10 clicks and zero signups. The mature report has **₹2,000 visible out of ₹2,500 (80%)**, ₹500 outside visible terms, 14 visible trials, and **₹156.25 campaign CPA**. The recent ₹80 of visible spend is pending. The careers query triggers two reasons but contributes **₹600 once** to spend under review. “Free trial” is protected. A founder who accepts the careers exclusion gets one ad-group-scoped exact-negative export row.

## 4. Architecture and repository

Use **React + TypeScript, FastAPI, PostgreSQL, one Python worker and a C++20 computation engine**. This fits a solo builder and lets the API and worker share a Python domain package that calls the in-process C++ extension via pybind11. The native module handles budget allocation, goal planning, performance ratios and binary evidence. C++ evaluates spend thresholds. Python handles grouping, eligibility and [local review and export](README.md). Use managed identity, a private object bucket for temporary uploads, and a PostgreSQL job table. A worker polls the database. The browser only talks to the application API and the identity provider. The worker owns provider reporting calls and file parsing.

| Directory | Responsibility | Boundary |
|---|---|---|
| `web/src/features/{onboarding,imports,audits,settings,scenarios}` | Forms, mapping preview, evidence drawer, decision queue, status polling | Render money from decimal strings; server owns calculations. |
| `api/routes/` | Request validation, authorization, idempotency, OpenAPI serialization | Enqueue slow work; each write has an explicit transaction. |
| `domain/` | Units, goal derivation, normalization, maturity, rule evaluation, scenario constraints | Pure functions, injected clock, deterministic outputs. |
| `core/` | C++20 allocation engine, pybind11 bindings and parity tests | Receives validated scenario inputs through the domain layer. No database or network access. |
| `adapters/` | Google reporting, Stripe events, identity, private object storage, mail | Translate provider-specific fields into canonical records. |
| `worker/` | Claim jobs, retry, run imports/audits, refresh facts, create digests | Same domain code and schema as API. |
| `db/migrations/`, `fixtures/`, `tests/` | Versioned schema, synthetic exports, golden results and integration fixtures | CI starts an isolated PostgreSQL database, migrates it, then exercises HTTP and worker flows. |

**Request path.** The API authenticates the user, checks workspace membership, opens a scoped transaction, records the requested job and commits. Return `202` and an identifier. The worker claims the job, verifies its input version, builds private results, and publishes them in one transaction. The UI polls the job with backoff and opens the result on success. For a modest CSV the first useful audit should arrive during the founder’s first session.

**Tenant boundary.** One workspace owns one Google Ads customer, one account currency/time zone, and one acquisition goal per audit. Allow several workspaces per sign-in. Each import is a self-contained snapshot of one date window. Reimports create new snapshots. Audits always name a snapshot and immutable goal version. Comparisons read separate snapshots and align cohorts; never union overlapping snapshots to calculate spend.

## 5. Import contract and data quality

**What the founder exports.** In Google Ads select Search campaigns, use a consistent network filter, select the date range, add Day, and download search terms. Get campaign and ad group IDs, names, search term, clicks, cost, impressions when available, and the chosen conversion measure. Optionally export the campaign table with the identical day/network/filter scope. Where a UI export only exposes a blend of goals, allow descriptive traffic analysis and disable goal-specific performance findings. Document the chosen action and counting method on import. Google omits some low-volume queries. [Google Ads search terms report](https://support.google.com/google-ads/answer/2472708?hl=en)

| Canonical field | Type / requirement | Mapping decision |
|---|---|---|
| `day` | ISO date, required | Account-local interaction date. Explicit locale for non-ISO input. Reject missing day. |
| `campaign_id`, `ad_group_id` | Nonempty text, required on terms | Keep leading zeros, scope IDs to the account. Campaign totals omit ad group. |
| `campaign_name`, `ad_group_name` | Optional text | Display fallbacks are IDs. A rename never changes identity. |
| `query` | Nonempty text on terms | Preserve the original; NFC, case-fold and collapse whitespace for grouping. Exact export uses reviewed original spelling. |
| `clicks`, `impressions` | Nonnegative integers; impressions optional | Blank impressions → null; reject clicks greater than reported impressions for this Search-only contract. |
| `cost` or `cost_micros` | Decimal currency or integer micros; exactly one | Require declared decimal/group separators and currency. Reject ambiguous forms, NaN, negatives and fractional micros. |
| `events` | Nonnegative decimal or null | Blank is unknown. Retain fractional credit. Binary mode requires integral outcomes bounded by clicks and verified semantics. |
| `event_key`, `mode` | Manifest-level | `action_credit`, `binary_verified` or `unknown`. A count of 3.0 by itself never verifies binary semantics. |
| `manifest` | Required | Account identity, currency, time zone, date range, network/filter fingerprint, event name, mode, source, export time, file kind and mapping version. |

**Parser sequence.** Limit an individual file to 10 MiB and a bundle to 100,000 rows initially. Validate the byte count during streaming. Decode UTF-8/BOM and UTF-16 BOM exports, detect comma/tab from a sample, allow safe quoted fields and newlines, show the detected header row, and obtain explicit confirmation of ambiguous mappings. Recognize platform header/footer rows by known export structure and separate totals from detail. Validate dates, field cardinality, currency, duplicate grain and JSON field types. Reject the whole import with row numbers when a required value fails. Sample preview errors can cap at 100; return total error count. Use a CSV library, never split raw lines on commas.

**Fact grain.** Within a snapshot: term fact = (day, campaign ID, ad group ID, normalized query); campaign fact = (day, campaign ID). MVP accepts a single network scope with no keyword/device/action breakdown in either spend file. Duplicate normalized grains require correction or a documented upstream aggregation of disjoint segments. Never guess whether duplicate rows represent duplicated downloads or distinct segments. One action is attached to the import; a separate conversion-action extract in the live connector gets joined at the existing grain after aggregating the selected action. Joining an action breakdown directly to spend can duplicate every rupee.

**Preview and commit.** Upload files to a private prefix, calculate a SHA-256 checksum, validate a sample, and return mapped headers, errors, expected grain, sample values and a draft revision. Committing freezes mapping, filters and all file hashes. The worker validates the full bundle into staging and atomically publishes a ready snapshot or a failed job. Protect identical commits with an idempotency key. Scope data fingerprints to the workspace and include the manifest and both files. Overlapping periods from different exports are legitimate new snapshots. Partial campaign totals yield an “incomplete denominator” banner until every included day/campaign has a comparable total.

## 6. Decision rules and statistical models

Evaluate in order. A rule emits a **reason**, an **action**, the IDs of supporting facts, a rule version and a short calculation. Multiple reasons can support one finding. A finding is unique per audit, campaign, ad group and normalized query. Keep tracking diagnostics at report level so a warning cannot increase the spend under review.

| Order | Inputs and rule | Output |
|---|---|---|
| 1 · Scope and tracking | Check date/source/goal compatibility, missing events, blended actions, mismatch with declared account and restated data. All-zero recorded events prompt a tracking review; they cannot prove tracking is broken. | Disable affected performance rules. If a provider confirms a disabled action, show that separate fact. |
| 2 · Maturity | Mature if `day <= account_local_as_of − lag_days`. Initial choice is the operator’s declared lag. Later use a conservative high percentile of observed delays, with a minimum sample and a buffer. | Separate pending clicks, spend and event credit. Show cutoff date. |
| 3 · Protection | Versioned product phrases, brand phrases, freemium terms and goals by scope. Token-sequence match, language-aware in later locales. Search every selected original spelling before export. | Protected or conflicting term becomes “keep/review manually”; omit negative suggestion. |
| 4 · Intent | Pilot supports English. For an invoicing tool that does not advertise jobs, whole tokens “career,” “careers” and “jobs” are candidate mismatches. Include product context and query scope. | Suggest an exact exclusion only for founder-configured mismatch, known zero mature events, no positive recent event, adequate spend (default one target CPA), and healthy tracking. “Free” alone carries no universal action. |
| 5 · Descriptive performance | If mature spend ≥3× target and known events = 0, flag “inspect spend.” For positive credit, flag high CPA for inspection only when credit ≥3 and CPA ≥1.5× target. | Show count, cost and ratio. With low signal, investigate the landing page and tracking first. |
| 6 · Evidence for sparse data | Only for verified one-success-per-click data. At the target CPA, a stable mean CPC implies a required click conversion probability. Evaluate the chance of seeing zero successes at that rate. | Add supporting evidence if this chance ≤0.05. Treat it as a diagnostic under assumptions, never a probability that an exclusion is correct. |
| 7 · Ranking and export | Sort actionable findings by eligible mature cost descending, then campaign ID, ad group ID, normalized query and finding ID. Freeze the order within an audit. | Aggregate distinct backing rows; export accepted exact exclusions; keep inspection-only findings in the audit. |

**Why a threshold needs clicks.** If CPC is ₹10 and target CPA is ₹200, required CVR is 0.05. With five clicks, getting zero trials has probability `0.95^5 ≈ 77.4%` even at target. With 60, it is `0.95^60 ≈ 4.61%`. Use `exp(n × log1p(−p))` for numerical stability, with explicit boundary handling. If average CPC already exceeds the target CPA, even a 100% binary CVR cannot meet it at that CPC. A changed auction mix, clustered clicks, or repeated looks across thousands of terms weakens this diagnostic. For bulk recommendations evaluate false positives on held-out accounts, and when using formal hypothesis tests control false discovery across the tested family. A human still reviews an exclusion.

**Bayesian estimation for campaign comparisons (B/C).** For genuinely binary outcomes, model `k ~ Binomial(n,p)`. Start with a documented prior `Beta(α,β)`, then update to `Beta(α+k, β+n−k)`. Example: a prior of `Beta(1,19)` has a 5% mean and 20 pseudo-clicks. Zero successes in 10 clicks gives `Beta(1,29)`, with a posterior mean of 3.33%. Compute the 5th and 95th percentiles with `scipy.stats.beta.ppf` for a 90% credible interval. Compare `P(p < CPC / target_CPA)` using the beta CDF. Priors and interval coverage should be calibrated on earlier, mature cohorts by campaign type. Exclude the evaluated cohort from prior fitting. Record the prior and training cutoff. Fractional, multi-event or platform-modeled credit stays descriptive; a grouped day/campaign bootstrap becomes an option after enough independent time blocks accumulate.

**Language models are optional.** Add a product-aware classifier only after collecting founder-labeled errors. Send the minimum redacted text, product context and allowed labels. Return structured `{label: buyer|research|irrelevant|ambiguous, reason, matched_phrase}`. Require a substantiated phrase and route ambiguous results for review. Cache on workspace, product-context hash, normalized text, model and prompt version. Use supervised evaluation on held-out workspaces, tracking precision of suggested exclusions, abstention rate, cost per audit, and errors on brand/freemium queries. On timeout or malformed output, display the deterministic report. Currency totals, evidence and authority to export always come from application code.

## 7. Runnable audit engine

Copy the first block into `audit_demo.py` and the second into `terms.csv`. Run `python3 audit_demo.py terms.csv` with Python 3.11+. This is the domain calculation after CSV mapping. It demonstrates the worked example, maturity, protections, fractional-credit handling and double-count prevention. The production ingestion and authorization boundaries are specified in sections 5, 8 and 9.

```python
import csv
import json
import math
import re
import sys
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal


@dataclass(frozen=True)
class Goal:
    target_micros: int
    lag_days: int
    mode: str
    tracking_verified: bool
    protected: tuple[str, ...] = ("free trial",)
    unrelated: tuple[str, ...] = ("career", "careers", "jobs")


def canonical(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def tokens(text):
    return re.findall(r"[^\W_]+", canonical(text))


def contains_phrase(text, phrase):
    haystack, needle = tokens(text), tokens(phrase)
    return bool(needle) and any(
        haystack[i:i + len(needle)] == needle for i in range(len(haystack))
    )


def money_int(value):
    amount = Decimal(value)
    if not amount.is_finite() or amount < 0 or amount != amount.to_integral_value():
        raise ValueError("Expected a nonnegative integer")
    return int(amount)


def audit(rows, goal, as_of):
    if goal.target_micros <= 0 or goal.lag_days < 0:
        raise ValueError("Invalid goal")
    if goal.mode not in {"binary_verified", "action_credit", "unknown"}:
        raise ValueError("Unknown event mode")
    cutoff = as_of - timedelta(days=goal.lag_days)
    groups, seen = defaultdict(list), set()
    visible, pending, known_events = 0, 0, Decimal(0)

    for row in rows:
        day = date.fromisoformat(row["day"])
        if day > as_of:
            raise ValueError("Interaction after audit date")
        key = (row["campaign_id"], row["ad_group_id"], canonical(row["query"]))
        if not all(key) or (key, day) in seen:
            raise ValueError("Empty identity or duplicate fact")
        seen.add((key, day))
        cost, clicks = money_int(row["cost_micros"]), money_int(row["clicks"])
        event = Decimal(row["events"]) if row["events"].strip() else None
        if event is not None:
            if not event.is_finite() or event < 0:
                raise ValueError("Invalid event credit")
            if goal.mode == "binary_verified" and (event % 1 or event > clicks):
                raise ValueError("Non-binary event data")
        mature = day <= cutoff
        groups[key].append((mature, cost, clicks, event))
        if mature:
            visible += cost
            if event is not None:
                known_events += event
        else:
            pending += cost

    findings = []
    for (campaign, group, query), history in groups.items():
        old = [item for item in history if item[0]]
        if not old or contains_any(query, goal.protected):
            continue
        if (not goal.tracking_verified or goal.mode == "unknown"
                or any(item[3] is None for item in old)):
            continue
        cost = sum(item[1] for item in old)
        clicks = sum(item[2] for item in old)
        events = sum((item[3] for item in old), Decimal(0))
        recent_conflict = any(
            not mature and (event is None or event > 0)
            for mature, _, _, event in history
        )
        reasons, action = [], "inspect"
        if (events == 0 and cost >= goal.target_micros and not recent_conflict
                and contains_any(query, goal.unrelated)):
            reasons.append("business_intent_mismatch")
            action = "review_exact_negative"
        if events == 0 and cost >= 3 * goal.target_micros:
            reasons.append("zero_events_at_3x_target")
        if events >= 3 and Decimal(cost) >= Decimal("1.5") * goal.target_micros * events:
            reasons.append("high_cpa")
        p_zero = None
        if reasons and goal.mode == "binary_verified" and clicks and events == 0:
            required = cost / (clicks * goal.target_micros)
            if required > 1:
                reasons.append("target_unreachable_at_observed_cpc")
            elif required > 0:
                p_zero = 0.0 if required == 1 else math.exp(clicks * math.log1p(-required))
                if p_zero <= 0.05:
                    reasons.append("zero_unlikely_at_target")
        if reasons:
            findings.append(dict(campaign=campaign, ad_group=group, query=query,
                                 action=action, reasons=reasons, clicks=clicks,
                                 events=str(events), cost_micros=str(cost),
                                 p_zero_at_target=p_zero))
    findings.sort(key=lambda f: (-int(f["cost_micros"]), f["campaign"],
                                 f["ad_group"], f["query"]))
    return dict(cutoff=cutoff.isoformat(), visible_mature_micros=str(visible),
                visible_pending_micros=str(pending), known_mature_events=str(known_events),
                under_review_micros=str(sum(int(f["cost_micros"]) for f in findings)),
                findings=findings)


def contains_any(text, phrases):
    return any(contains_phrase(text, phrase) for phrase in phrases)


if __name__ == "__main__":
    example = Goal(200_000_000, 14, "binary_verified", True)
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as src:
        print(json.dumps(audit(csv.DictReader(src), example, date(2026, 11, 29)), indent=2))
```

```csv
day,campaign_id,ad_group_id,query,clicks,cost_micros,events
2026-11-01,101,201,invoice software careers,60,600000000,0
2026-11-01,101,201,free trial invoicing software,40,400000000,4
2026-11-01,101,201,designer invoice app,100,1000000000,10
2026-11-26,101,201,invoice app jobs,8,80000000,0
```

Expected: mature visible cost `2000000000`, pending visible cost `80000000`, under review `600000000`, known mature events `14`, one finding, and `p_zero_at_target ≈ 0.04607`. Two business reasons and one statistical annotation point to the same term. Change the mode to `action_credit` to see the same observed spend with the probability omitted. Production export resolves the reviewed spelling from source rows and checks the latest conflicts immediately before download.

**Campaign totals fixture** for the ingestion and reconciliation tests:

```csv
day,campaign_id,clicks,cost_micros,events
2026-11-01,101,250,2500000000,16
2026-11-26,101,10,100000000,0
```

## 8. PostgreSQL schema

Use application-generated UUIDs and parameterized SQL. Execute the following two DDL blocks in order in a new PostgreSQL database. The first block supports release A. The second supports B/C. All account-derived foreign keys carry `w` (workspace ID); identities for campaigns/ad groups come from the scoped provider, and display names live on snapshots. JSONB holds versioned settings or immutable evidence with application-level schemas given below. Keep money, facts, decisions, ownership and job state in typed columns.

**Migration 001 — account, upload, audit and review**

```sql
CREATE TABLE app_users (
  id uuid PRIMARY KEY, issuer text NOT NULL, subject text NOT NULL,
  email text, created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (issuer, subject)
);
CREATE TABLE workspaces (
  id uuid PRIMARY KEY, name text NOT NULL, currency char(3) NOT NULL,
  tz text NOT NULL, account_key text NOT NULL, product_context text NOT NULL,
  preferences jsonb NOT NULL, creation_hash text NOT NULL, revision integer NOT NULL DEFAULT 1,
  state text NOT NULL DEFAULT 'active' CHECK(state IN ('active','deleting')),
  created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE deletion_receipts (
  id uuid PRIMARY KEY, workspace_ref uuid NOT NULL UNIQUE,
  requested_by uuid NOT NULL REFERENCES app_users(id),
  state text NOT NULL CHECK(state IN ('pending','purging','complete','failed')),
  requested_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP, completed_at timestamptz
);
CREATE TABLE members (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES app_users(id),
  role text NOT NULL CHECK (role IN ('owner','editor','viewer')),
  PRIMARY KEY (w,user_id)
);
CREATE TABLE goals (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE, id uuid NOT NULL,
  version integer NOT NULL CHECK (version > 0), event_key text NOT NULL,
  target_micros bigint NOT NULL CHECK (target_micros > 0),
  lag_days integer NOT NULL CHECK (lag_days BETWEEN 0 AND 365),
  assumptions jsonb NOT NULL, protected_phrases jsonb NOT NULL, unrelated_phrases jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (w,id), UNIQUE (w,version)
);
CREATE TABLE imports (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE, id uuid NOT NULL,
  state text NOT NULL CHECK (state IN ('draft','queued','ready','failed','expired')),
  revision integer NOT NULL DEFAULT 1, start_day date NOT NULL, end_day date NOT NULL,
  source text NOT NULL CHECK (source IN ('csv','google','sample')),
  event_key text NOT NULL, mode text NOT NULL CHECK (mode IN ('unknown','action_credit','binary_verified')),
  manifest jsonb NOT NULL, fingerprint text, diagnostics jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (w,id), CHECK (end_day >= start_day)
);
CREATE TABLE import_files (
  w uuid NOT NULL, import_id uuid NOT NULL, kind text NOT NULL CHECK (kind IN ('terms','campaigns')),
  object_key text NOT NULL, sha256 text NOT NULL, byte_count bigint NOT NULL CHECK (byte_count >= 0),
  mapping jsonb NOT NULL, expires_at timestamptz NOT NULL,
  PRIMARY KEY (w,import_id,kind),
  FOREIGN KEY (w,import_id) REFERENCES imports(w,id) ON DELETE CASCADE
);
CREATE TABLE term_days (
  w uuid NOT NULL, import_id uuid NOT NULL, id uuid NOT NULL, day date NOT NULL,
  campaign_id text NOT NULL, campaign_name text, ad_group_id text NOT NULL, ad_group_name text,
  query_raw text NOT NULL, query_norm text NOT NULL,
  clicks bigint NOT NULL CHECK (clicks >= 0), impressions bigint CHECK (impressions >= clicks),
  cost_micros bigint NOT NULL CHECK (cost_micros >= 0), events numeric CHECK (events >= 0),
  PRIMARY KEY (w,import_id,id), UNIQUE (w,import_id,day,campaign_id,ad_group_id,query_norm),
  FOREIGN KEY (w,import_id) REFERENCES imports(w,id) ON DELETE CASCADE
);
CREATE TABLE campaign_days (
  w uuid NOT NULL, import_id uuid NOT NULL, day date NOT NULL, campaign_id text NOT NULL,
  campaign_name text, clicks bigint NOT NULL CHECK (clicks >= 0),
  impressions bigint CHECK (impressions >= clicks),
  cost_micros bigint NOT NULL CHECK (cost_micros >= 0), events numeric CHECK (events >= 0),
  PRIMARY KEY (w,import_id,day,campaign_id),
  FOREIGN KEY (w,import_id) REFERENCES imports(w,id) ON DELETE CASCADE
);
CREATE TABLE jobs (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE, id uuid NOT NULL, kind text NOT NULL,
  dedupe_key text NOT NULL, payload jsonb NOT NULL,
  state text NOT NULL CHECK (state IN ('queued','running','retry','succeeded','failed')),
  attempts integer NOT NULL DEFAULT 0, run_after timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
  lease_token uuid, lease_until timestamptz, result jsonb, error_code text,
  updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (w,id), UNIQUE (w,kind,dedupe_key)
);
CREATE INDEX jobs_claim ON jobs(state,run_after,lease_until);
CREATE TABLE idempotency (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE, actor text NOT NULL,
  operation text NOT NULL, key text NOT NULL, request_hash text NOT NULL,
  status integer NOT NULL, response jsonb NOT NULL, expires_at timestamptz NOT NULL,
  PRIMARY KEY (w,actor,operation,key)
);
CREATE TABLE audits (
  w uuid NOT NULL, id uuid NOT NULL, import_id uuid NOT NULL, goal_id uuid NOT NULL,
  job_id uuid NOT NULL, as_of date NOT NULL, engine_version text NOT NULL,
  state text NOT NULL CHECK (state IN ('queued','ready','failed')),
  settings jsonb NOT NULL, summary jsonb, created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (w,id), UNIQUE(w,id,import_id),
  FOREIGN KEY (w,import_id) REFERENCES imports(w,id) ON DELETE CASCADE,
  FOREIGN KEY (w,goal_id) REFERENCES goals(w,id),
  FOREIGN KEY (w,job_id) REFERENCES jobs(w,id)
);
CREATE TABLE findings (
  w uuid NOT NULL, audit_id uuid NOT NULL, id uuid NOT NULL, import_id uuid NOT NULL,
  campaign_id text NOT NULL, ad_group_id text NOT NULL, query_norm text NOT NULL,
  action text NOT NULL CHECK (action IN ('inspect','review_exact_negative')),
  reasons jsonb NOT NULL, evidence jsonb NOT NULL, cost_micros bigint NOT NULL CHECK(cost_micros >= 0),
  review_state text NOT NULL DEFAULT 'open' CHECK(review_state IN ('open','accepted','dismissed')),
  revision integer NOT NULL DEFAULT 1, applied_at timestamptz,
  PRIMARY KEY (w,audit_id,id), UNIQUE(w,audit_id,id,import_id),
  UNIQUE(w,audit_id,campaign_id,ad_group_id,query_norm),
  FOREIGN KEY (w,audit_id,import_id) REFERENCES audits(w,id,import_id) ON DELETE CASCADE
);
CREATE INDEX finding_queue ON findings(w,audit_id,review_state,cost_micros DESC,id);
CREATE TABLE finding_facts (
  w uuid NOT NULL, audit_id uuid NOT NULL, finding_id uuid NOT NULL, import_id uuid NOT NULL,
  term_day_id uuid NOT NULL, PRIMARY KEY (w,audit_id,finding_id,term_day_id),
  FOREIGN KEY (w,audit_id,finding_id,import_id) REFERENCES findings(w,audit_id,id,import_id) ON DELETE CASCADE,
  FOREIGN KEY (w,import_id,term_day_id) REFERENCES term_days(w,import_id,id) ON DELETE CASCADE
);
CREATE TABLE audit_log (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE, id uuid NOT NULL,
  actor text NOT NULL, verb text NOT NULL, entity_type text NOT NULL, entity_id text NOT NULL,
  detail jsonb NOT NULL, at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (w,id)
);
CREATE TABLE exports (
  w uuid NOT NULL, id uuid NOT NULL, audit_id uuid NOT NULL, actor uuid NOT NULL REFERENCES app_users(id),
  rows_snapshot jsonb NOT NULL, sha256 text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (w,id),
  FOREIGN KEY (w,audit_id) REFERENCES audits(w,id) ON DELETE CASCADE
);
```

**Migration 002 — monitoring, attribution, billing and scenarios**

```sql
CREATE TABLE connections (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE, id uuid NOT NULL UNIQUE,
  provider text NOT NULL CHECK(provider IN ('google','stripe_revenue')),
  provider_account text, secret_ref text, state text NOT NULL,
  config jsonb NOT NULL, cursor_state jsonb NOT NULL, last_success_at timestamptz,
  PRIMARY KEY(w,id), UNIQUE(w,provider)
);
CREATE TABLE oauth_states (
  state_hash text PRIMARY KEY, w uuid NOT NULL, connection_id uuid NOT NULL,
  actor uuid NOT NULL REFERENCES app_users(id), verifier_ref text, expires_at timestamptz NOT NULL,
  consumed_at timestamptz, FOREIGN KEY(w,connection_id) REFERENCES connections(w,id) ON DELETE CASCADE
);
CREATE TABLE workspace_keys (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE, id uuid NOT NULL UNIQUE,
  key_hash text NOT NULL UNIQUE, purpose text NOT NULL, expires_at timestamptz, revoked_at timestamptz,
  PRIMARY KEY(w,id)
);
CREATE TABLE touches (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE, id uuid NOT NULL,
  event_key text NOT NULL, customer_ref text NOT NULL, occurred_at timestamptz NOT NULL,
  campaign_id text, click_kind text, click_secret_ref text, consent jsonb NOT NULL,
  PRIMARY KEY(w,id), UNIQUE(w,event_key)
);
CREATE INDEX touch_match ON touches(w,customer_ref,occurred_at DESC);
CREATE TABLE provider_events (
  w uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE, channel text NOT NULL,
  provider_account text NOT NULL, event_id text NOT NULL, object_ref text NOT NULL,
  payload_ref text, received_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
  state text NOT NULL, PRIMARY KEY(w,channel,provider_account,event_id)
);
CREATE TABLE invoices (
  w uuid NOT NULL, connection_id uuid NOT NULL, invoice_ref text NOT NULL, customer_ref text NOT NULL,
  paid_at timestamptz NOT NULL, paid_micros bigint NOT NULL CHECK(paid_micros >= 0),
  refund_micros bigint NOT NULL DEFAULT 0 CHECK(refund_micros BETWEEN 0 AND paid_micros),
  currency char(3) NOT NULL, eligible boolean NOT NULL,
  PRIMARY KEY(w,connection_id,invoice_ref),
  FOREIGN KEY(w,connection_id) REFERENCES connections(w,id) ON DELETE CASCADE
);
CREATE TABLE acquisitions (
  w uuid NOT NULL, customer_ref text NOT NULL, connection_id uuid NOT NULL, invoice_ref text NOT NULL,
  touch_id uuid, policy_version text NOT NULL, calculated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY(w,customer_ref),
  FOREIGN KEY(w,connection_id,invoice_ref) REFERENCES invoices(w,connection_id,invoice_ref) ON DELETE CASCADE,
  FOREIGN KEY(w,touch_id) REFERENCES touches(w,id)
);
CREATE INDEX acquisitions_touch ON acquisitions(w,touch_id);
CREATE TABLE deliveries (
  w uuid NOT NULL, customer_ref text NOT NULL, destination text NOT NULL, revision integer NOT NULL,
  operation text NOT NULL CHECK(operation IN ('create','adjust','retract')),
  transaction_ref text NOT NULL, request_ref text, state text NOT NULL, attempts integer NOT NULL DEFAULT 0,
  last_error text, PRIMARY KEY(w,customer_ref,destination,revision),
  FOREIGN KEY(w,customer_ref) REFERENCES acquisitions(w,customer_ref)
);
CREATE TABLE subscriptions (
  w uuid PRIMARY KEY REFERENCES workspaces(id) ON DELETE CASCADE,
  billing_customer text UNIQUE, subscription_ref text UNIQUE, plan text NOT NULL, state text NOT NULL,
  period_end timestamptz, grace_until timestamptz, updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE scenarios (
  w uuid NOT NULL, id uuid NOT NULL, audit_id uuid NOT NULL, job_id uuid NOT NULL,
  inputs jsonb NOT NULL, model_version text NOT NULL, result jsonb,
  state text NOT NULL CHECK(state IN ('queued','ready','insufficient','infeasible','failed')),
  created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(w,id),
  FOREIGN KEY(w,audit_id) REFERENCES audits(w,id) ON DELETE CASCADE,
  FOREIGN KEY(w,job_id) REFERENCES jobs(w,id)
);
```

**Typed JSON payloads.** Validate on write with Pydantic, store `schema_version` on versioned objects, and expose a registered serializer per version.

| Field | Required entries |
|---|---|
| `workspaces.preferences` | `digest_enabled`, verified-recipient user ID or null, preferred local weekday/hour, retention plan. Defaults off. |
| `goals.assumptions` | Target source, price micros, gross margin, payback months, other CAC and optional trial-to-paid rate. A manual target records its author and reason. |
| `imports.manifest / diagnostics` | Section 5 fields, source timezone/filters and tracking attestation with date, evidence and verifier. Diagnostics include rejected rows, coverage scope, distinct date ranges, warnings, and excluded totals. |
| `audits.settings / summary` | Frozen rules, thresholds, phrases, conversion definition, cutoff, baseline version, optional paid-attribution snapshot timestamp; typed totals and warning codes. |
| `findings.evidence / reasons` | Selected action, raw query for display, scope, clicks, spend, event credit, model eligibility, probability if available, cutoff, and reason codes with thresholds. Relational links enumerate supporting facts. |
| `exports.rows_snapshot` | Ordered rows with finding ID/revision, exact spelling, campaign/ad group, match type, reviewer and decision timestamp. Preserve a stable serialization for reproducible bytes. |
| `connections.config / cursor_state` | Selected customer, manager ID if applicable, event action, network filter, timezone, currency, lookback, last published snapshot and provider watermark. Credentials reside in a secret store. |
| `touches.consent` | Allowed purposes, capture timestamp, notice version and withdrawal state. Click identifiers are recoverable only through a scoped secret reference until expiry. |
| `scenarios.inputs / result` | Baseline budget by campaign, cap, floors, ceilings, locks, model training window, seed, scenario allocation, reserve, outcome ranges, diagnostics and assumption text. |

**Database enforcement.** Enforce `events <= clicks` and integrality in binary mode during staging against the import manifest. Validate currency codes and IANA time zones at workspace creation. Freeze account identity, currency and time zone after the first ready snapshot. Serialize goal version creation with a workspace row lock. Lock membership changes so every active workspace has an owner. Use snapshot-specific joins; adding cost across different import IDs is an application error.

**Row security.** Install row-level security in a separate production migration for every workspace-owned table. The API must first resolve the authenticated immutable `(issuer,subject)` and authorized workspace through a narrowly scoped membership lookup. Inside a transaction, set `app.workspace_id` with `set_config(..., true)`. Use the following pattern for tables with `w`, and `id` as tenant key on `workspaces`. Apply `FORCE ROW LEVEL SECURITY` and run API/worker roles without owner, superuser or `BYPASSRLS` privileges. Make the membership bootstrap and webhook routing explicit narrow lookups with dedicated privileges. Never let callers set the tenant context through request body fields. [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)

```sql
ALTER TABLE term_days ENABLE ROW LEVEL SECURITY;
ALTER TABLE term_days FORCE ROW LEVEL SECURITY;
CREATE POLICY workspace_only ON term_days
  USING (w = NULLIF(current_setting('app.workspace_id', true), '')::uuid)
  WITH CHECK (w = NULLIF(current_setting('app.workspace_id', true), '')::uuid);
```

**Correct aggregation for a report.** Summing distinct amounts would undercount two different ₹300 rows. Deduplicate their identities, then sum the costs. Bind the workspace and audit as query parameters.

```sql
WITH backing AS (
  SELECT DISTINCT w, import_id, term_day_id
  FROM finding_facts WHERE w = $1 AND audit_id = $2
)
SELECT COALESCE(SUM(t.cost_micros), 0) AS under_review_micros
FROM backing b JOIN term_days t
  ON (t.w,t.import_id,t.id) = (b.w,b.import_id,b.term_day_id);
```

**Migrations and deletion.** Use Alembic with immutable revisions. Add nullable columns, deploy readers, backfill in small batches, add constraints, then switch writers. Archive old audit settings and evidence schema versions. Purge in dependency order (deliveries, acquisitions, dependent artifacts, facts, connections, workspace), revoke vendor credentials, and schedule object/secret removal with retries. Preserve a minimal deletion receipt outside the deleted tenant prefix with no query or customer text.

## 9. HTTP API

Use `/v1` for public application routes. **W** below expands to `/v1/workspaces/{w}`. `A` expands to `W/audits/{audit_id}`. All IDs except provider IDs are UUIDs. `R` = member read, `E` = editor or owner, `O` = owner. Restrict sensitive exports and billing links to their specified roles. The managed identity provider owns sign-in, password recovery and verified email. The application consumes its access tokens and never stores passwords.

**Common contract.** Authenticate via verified bearer token (issuer, audience, signature, expiry). Browser requests use an identity-provider SDK or a same-origin backend session; cookie-based mutation routes require CSRF protection. Application API list responses are `{items,next_cursor}`, default limit 25, maximum 100. Bind opaque cursors to workspace, filters, sort and final ID. All times are RFC 3339 UTC timestamps; `day` and `as_of` are account-local dates. Reject unknown request fields and out-of-range limits.

Use `Idempotency-Key` for create, commit, audit, export, simulation, checkout and manual sync. Scope by actor + tenant + method/path; compare canonical request hash. In a single transaction reserve the key, write the resource and cached response, then commit. On exact replay return original status and body. On concurrent request, wait on the unique key or return retryable `409 request_in_progress`. A different body with the same key returns `409 idempotency_conflict`. Keep keys for at least 24 hours. Bootstrap workspace creation uses a client-generated `workspace_id`; in one transaction create workspace + owner, and on a retry allow replay only for that owner with matching original fields. Provider redirects/secret-bearing checkout URLs are short-lived; repeat an expired checkout with a fresh key.

### Release A endpoints

| Method and path | Access | Input → successful response and behavior |
|---|---|---|
| `GET /v1/me` | User | → `200 {id,email,workspaces:[{id,name,role}]}`; first login creates user by immutable subject. |
| `POST /v1/workspaces` | User | `{workspace_id,name,account_key,currency,tz,product_context}` → `201 {id,role,revision}`; initializes owner and defaults. |
| `GET W` | R | → `200` workspace metadata, role, immutable scope and preferences. |
| `PATCH W` | O | `If-Match` revision; `{name?,product_context?,preferences?}` → `200` updated workspace + revision. Changing product context affects new audits. |
| `POST /v1/planner` | Public, rate-limited | `{price_micros,gross_margin,payback_months,other_cac_micros,trial_to_paid?}` → `200 {paid_ceiling_micros,trial_target_micros,reason}`. Stateless. Rates in [0,1], positive price/months, nonnegative other CAC. |
| `POST W/goals` | E | `{event_key,target_micros,lag_days,assumptions,protected_phrases,unrelated_phrases}` → `201 {id,version,...}`. Creates an immutable goal version. |
| `GET W/goals` | R | `?limit&cursor` → `200` most recent version first. Returns full assumptions and vocabulary. |
| `POST W/imports` | E | `{start_day,end_day,event_key,mode,manifest}` → `201 {id,state:"draft",revision}`. Server resolves account identity from W. |
| `PUT W/imports/{i}/files/{kind}` | E | `multipart/form-data` with `file`; `kind=terms\|campaigns`; draft revision in `If-Match` → `200 {sha256,byte_count,revision,detected_headers}`. Replacing a slot invalidates the prior preview. |
| `POST W/imports/{i}/preview` | E | `{revision,mappings:{terms:{...},campaigns?:{...}},locale}` → `200 {sample_rows,diagnostics,can_commit,revision}`. Save preview/mapping; mutation requires matching revision. |
| `POST W/imports/{i}/commit` | E | `{revision}` → `202 {job_id,import_id,state:"queued"}`. Require terms slot and valid preview. |
| `GET W/imports/{i}` | R | → `200` state, manifest summary, diagnostics, latest revision and parse/validation job link. |
| `GET W/imports` | R | `?state&cursor` → `200` import history. |
| `GET W/jobs/{j}` | R | → `200 {id,kind,state,attempts,result?,error_code?,updated_at}`. Withhold raw provider payload and internal object paths. |
| `POST W/audits` | E | `{import_id,goal_id,as_of}` → `202 {audit_id,job_id}`. Require ready import, compatible scope and goal; freeze settings. Disallow historical as-of earlier than snapshot availability for a purported historical replay. |
| `GET W/audits` | R | `?cursor&state` → `200` audit history with summary cards. |
| `GET A` | R | → `200 {id,state,as_of,goal,cutoff,summary,warnings,engine_version}`. Queued audit has `summary:null`. |
| `GET A/findings` | R | `?state&action&campaign_id&cursor&limit` → `200` ranked evidence cards; encode the complete section 6 ordering tuple in the cursor. |
| `GET A/findings/{f}` | R | → `200` finding, supporting dates/aggregates, reasons, revision and decision history. Paginate long backing-row lists separately. |
| `GET A/findings/{f}/facts` | R | `?cursor&limit` → `200` source rows for this finding in this snapshot. |
| `PATCH A/findings/{f}` | E | `If-Match` revision; `{review_state,reason?,applied_at?}` → `200` updated decision and revision. Dismissal needs a reason; recording application requires accepted `review_exact_negative`. Undo clears application or records its reversal explicitly in the log. |
| `POST A/exports` | E | `{finding_ids:[...],format:"csv"}` → `201 {export_id,row_count,sha256}`. Reject the entire selection with conflict details if any row fails final checks. |
| `GET W/exports/{e}/content` | E | → `200 text/csv` attachment with deterministic bytes for the immutable export. |
| `DELETE W` | O | `If-Match` revision plus `{confirm_account_key}` → `202 {receipt_id}`. Revoke access immediately and return a receipt before the purge workflow. |
| `GET /v1/deletion-receipts/{receipt_id}` | Original requesting owner | → `200 {state,requested_at,completed_at}`. Authorize against `requested_by` even after workspace deletion. |

**Review decisions.** Allowed review transitions are open → accepted/dismissed, and accepted/dismissed → open. A reason correction to the same state increments the revision. Require a separate `applied_at` only for a founder-confirmed application. If a currently applied action is reopened, require an explicit reversal reason and timestamp in the log. Before creating an export verify current protection rules, latest available compatible outcomes, permissions and scope. Block changed evidence and show the finding requiring a fresh audit. Preserve historical exports, visibly timestamped. CSV columns: `campaign_id, ad_group_id, negative_keyword, match_type`, with `match_type=exact` and raw keyword text. This is a human-review CSV; show `[keyword]` separately for UI copy/paste. Omit control characters and provider-unsupported phrases, quote with a CSV library, neutralize spreadsheet formula-leading cells and keep a separate validated copy action for raw text.

### Release B/C endpoints

| Method and path | Access | Input → successful response and behavior |
|---|---|---|
| `GET W/connections` | R | → `200` provider, account display ID, health, last success, reconnect status. Secrets never appear. |
| `POST W/connections/google/start` | O | `{return_view:"settings"}` → `200 {authorization_url}`; uses expiring state bound to workspace and actor. |
| `GET /v1/oauth/google/callback` | Signed-in initiating owner + state | `?code&state` → `303` to fixed settings path after exchanging code. Denied consent returns a visible connection error. |
| `GET W/connections/google/accounts` | O | → `200` redacted accessible customer candidates and manager context after consent. |
| `PUT W/connections/google/account` | O | `{customer_id,login_customer_id?,action_id,network_scope}` → `200` verified account. Verify currency, timezone, permissions, and workspace binding. |
| `POST W/connections/stripe-revenue` | O | `{account_ref}` → `201 {connection_id,webhook_url,state:"awaiting_setup"}`. The owner registers this URL in the merchant’s Stripe account to obtain its signing secret. |
| `PUT W/connections/stripe-revenue/credentials` | O | `{webhook_signing_secret,restricted_read_key}` over TLS → `200 {connection_id,state}`. Bind the credential to the declared merchant account, verify a signed test delivery for the relevant mode, then enable processing. Use the same endpoint to rotate secrets. |
| `DELETE W/connections/{provider}` | O | → `204`; revoke/delete credentials, stop future jobs and make historical snapshots explicitly stale. |
| `POST W/syncs` | E | `{provider,start_day,end_day}` → `202 {job_id}`. Validate maximum lookback/entitlement; provider = google or stripe_revenue. |
| `POST W/keys` | O | `{purpose:"attribution_write",expires_at}` → `201 {id,secret}` shown once, hashed at rest. |
| `DELETE W/keys/{k}` | O | → `204`. Immediately invalidate the key. |
| `POST /v1/attribution/touches` | Scoped merchant server key | `{event_key,customer_ref,occurred_at,campaign_id?,click_id?,click_kind?,consent}` → `201 {id}` or replay. Workspace derives from key. A signature-enabled merchant backend attests the customer mapping. |
| `POST /v1/hooks/revenue/{connection_id}` | Merchant Stripe signature | Signed raw body → `200` after durable inbox + job commit. Resolve workspace by registered endpoint, verify signing secret and configured account/livemode. |
| `GET W/acquisition-summary` | R | `?import_id&from&to&as_of` → `200` campaign cohort cost, first-payer count, paid CAC, match coverage, eligibility and unmatched count. |
| `PUT W/connections/google/feedback` | O | `{enabled,destination_action?,consent_policy_version?}` → `200`. Explicit opt-in; validate destination and test event before enabling outbound paid events. |
| `GET W/deliveries` | E | `?state&cursor` → `200` per-event diagnostic status and request reference. |
| `GET W/billing` | O | → `200` offering, subscription state, entitlements, allowance usage and renewal date. |
| `POST W/billing/checkout` | O | `{plan:"monitor"}` → `201 {checkout_url}` for a server-configured price ID and workspace. |
| `POST W/billing/portal` | O | Empty body → `201 {portal_url}` for the authorized workspace billing customer. |
| `POST /v1/hooks/billing` | AdYield’s Stripe signature | Signed raw body → `200` after durable deduplication. Uses AdYield billing credentials and endpoint secret. |
| `POST W/scenarios` | E | `{audit_id,budget_micros,baseline,limits,locks,reserve_micros,horizon_days}` → `202 {scenario_id,job_id}`. Inputs use a common monthly horizon by default. |
| `GET W/scenarios/{s}` | R | → `200` scenario with state, baseline, proposal, intervals, model version and reason for abstention/infeasibility. |

Release A provisions a sole owner. Roles support a managed pilot where additional verified members are provisioned by an authorized operator. Self-serve invitations and ownership transfer are later product extensions; the listed HTTP surface covers A–C. `GET /health/live` is process liveness and `GET /health/ready` checks database and schema compatibility. Restrict detailed worker/metrics diagnostics to internal infrastructure.

**Worked HTTP exchange.** The strings in angle brackets below stand for UUIDs received in preceding responses. The example assumes the terms upload has already passed preview.

```http
POST /v1/workspaces/<workspace>/imports/<import>/commit HTTP/1.1
Authorization: Bearer <access-token>
Idempotency-Key: example-commit-1
Content-Type: application/json

{"revision":3}
```

```json
{"job_id":"<job>","import_id":"<import>","state":"queued"}
```

Poll the job to `succeeded`, post the audit using the immutable goal ID and `as_of="2026-11-29"`, then poll its job. The resulting `summary` includes:

```json
{
  "currency": "INR",
  "cutoff": "2026-11-15",
  "mature_campaign_cost_micros": "2500000000",
  "mature_visible_cost_micros": "2000000000",
  "visible_coverage": "0.8",
  "mature_campaign_events": "16",
  "campaign_cpa_micros": "156250000",
  "visible_pending_cost_micros": "80000000",
  "under_review_micros": "600000000",
  "measured_savings_micros": null
}
```

**Error envelope.** Return `{error:{code,message,fields?,request_id,retryable}}`. Use `400` malformed syntax, `401` invalid credentials, `403` insufficient role/entitlement, `404` missing or inaccessible object, `409` conflicting immutable state/idempotency, `412` stale revision, `413` file too large, `415` unsupported file, `422` invalid mapping or scope, `429` rate limit with `Retry-After` and `503` transient dependency failure. Jobs expose stable error codes such as `missing_day`, `mixed_currency`, `conversion_scope_unknown` and `provider_auth_revoked`. Goal-unknown is a warning if the user explicitly chooses a traffic-only audit. Empty collections return `200` with an empty array.

**Endpoint implementation pattern.** Inside a FastAPI handler, authenticate and authorize first, parse the strong integer ETag (`If-Match: "3"`), validate the transition, and run the update and history insert in one database transaction. This concrete SQL fragment belongs inside that transaction after the current row has been locked and the transition checked. A zero-row update after an authorized lookup returns `412`. Do not send a successful HTTP response until the transaction commits.

```sql
UPDATE findings
SET review_state = $4, applied_at = $5, revision = revision + 1
WHERE w = $1 AND audit_id = $2 AND id = $3 AND revision = $6
RETURNING id, review_state, applied_at, revision;
```

## 10. Workers and external integrations

**Job lifecycle.** `queued → running → succeeded`; a transient failure becomes `retry` with `run_after`, and a permanent failure becomes `failed`. Claim a small batch in a short transaction. Heartbeat long jobs. Every completion and publication must match the current lease token and an unexpired lease. A worker whose lease expired can finish its local computation, but its database commit must fail. Make retries safe using job dedupe keys, input versions, staged data, provider object IDs and atomic publication. Separate queues logically by `kind` to prevent a backfill from starving audits.

```sql
WITH picked AS (
  SELECT w,id FROM jobs
  WHERE (state IN ('queued','retry') AND run_after <= CURRENT_TIMESTAMP)
     OR (state = 'running' AND lease_until < CURRENT_TIMESTAMP)
  ORDER BY run_after,id
  LIMIT 1 FOR UPDATE SKIP LOCKED
)
UPDATE jobs j SET state='running', attempts=j.attempts+1,
  lease_token=$1, lease_until=CURRENT_TIMESTAMP + INTERVAL '2 minutes',
  updated_at=CURRENT_TIMESTAMP
FROM picked WHERE (j.w,j.id)=(picked.w,picked.id)
RETURNING j.w,j.id,j.kind,j.payload,j.lease_token;
```

A narrow dispatcher can claim job metadata across tenants; workers switch to a scoped role before reading payloads and facts. Retry timeouts, rate limits and suitable 5xx responses with jitter and provider retry hints. For example, cap at five attempts and surface a user-actionable reason. Invalid data and revoked credentials require correction or reconnect. Record provider request IDs. Retrying a partially streamed upload never publishes a partial day.

**Google Ads reporting (B).** As of 29 November 2026, new Google Ads API access is managed through the Google Cloud project. Google sunset the legacy developer-token onboarding flow on 9 September 2026. Enable the API, create OAuth credentials, configure consent, obtain the appropriate production access/permissible use, and select a supported API/SDK version. Validate real reporting in an authorized pilot account. Test access alone is insufficient for production accounts. The Google Ads OAuth scope is broad; restrict the reporting adapter to allowlisted reporting methods and prefer a read-only Google Ads user for this connection. [Google access changes](https://developers.google.com/google-ads/api/docs/api-policy/developer-token) · [Access levels](https://developers.google.com/google-ads/api/docs/api-policy/access-levels) · [OAuth](https://developers.google.com/google-ads/api/docs/oauth/overview)

1. Generate one-time state bound to initiating owner, workspace and fixed redirect. Use PKCE where supported by the OAuth client. Exchange the code server-side, protect refresh tokens through a secret manager, and verify account selection. A manager account can expose many customers; the founder selects one serving customer.
2. Fetch terms and independent campaign totals with the same customer, network filter, days and channel. Use stable provider IDs. Fetch spend/clicks separately from conversion-action segmentation. Join aggregated action credit onto the existing fact grain. Only fill zero for missing conversion rows after verifying both the selected action and successful complete coverage of the action query. Otherwise store null.
3. Publish one immutable bundle for each completed window. Refresh a rolling lookback at least as long as the configured lag and compatible attribution window, subject to account limits. Keep source-observed time and audit creation time so late conversions can produce a revised audit without silently changing the previous one.
4. Expose sync health, last successful window, scope, warnings, permissions and reconnect status. Rate-limit per project/customer. Resume failed windows from the last committed boundary. Validate field compatibility on the selected API version during CI and before a version upgrade. [Reporting streams](https://developers.google.com/google-ads/api/docs/reporting/streaming) · [Search term fields](https://developers.google.com/google-ads/api/fields/v26/search_term_view)

Starting GAQL for Google Search traffic, excluding partners in this example. Use server-validated dates and fixed query templates. Run an analogous campaign query with `FROM campaign` and omit term/ad-group fields. Run another query per grain selecting `segments.conversion_action` and `metrics.conversions` for the chosen primary action; configure an appropriate action-credit measure if onboarding supports secondary actions later.

```sql
SELECT segments.date, campaign.id, ad_group.id, search_term_view.search_term,
       metrics.impressions, metrics.clicks, metrics.cost_micros
FROM search_term_view
WHERE segments.date BETWEEN '2026-11-01' AND '2026-11-28'
  AND campaign.advertising_channel_type = 'SEARCH'
  AND segments.ad_network_type = 'SEARCH'
```

**Revenue attribution (B).** There are two independent Stripe uses. A merchant’s Stripe account supplies their SaaS customer payments. AdYield’s own Stripe account bills the merchant for using AdYield. Give each a separate webhook route, signing secret, inbox namespace, credentials and test fixtures. Distinguish test and live mode throughout.

1. A merchant stores a consented ad click and campaign ID with a first-party session. At signup its backend maps that session to an opaque merchant customer reference and posts a touch using its scoped server key. Define one deterministic mapping to the customer reference the Stripe adapter will see. For Stripe IDs, use the same workspace-specific keyed HMAC on both adapters. Raw email is unnecessary.
2. Receive Stripe events, verify the signature against the **raw bytes**, resolve the endpoint/account, durably record the provider event and enqueue work in one transaction. Then return 2xx. Duplicate event IDs are acknowledged. Different events about the same invoice also deduplicate by business key. Events may arrive out of order. Use the provider API to retrieve current objects, and reconcile missed periods. [Stripe webhooks](https://docs.stripe.com/webhooks) · [Subscription events](https://docs.stripe.com/billing/subscriptions/webhooks)
3. For an invoice, identify a positively settled subscription payment under the merchant’s eligibility policy. Exclude zero-value trials, test data, failed invoices, manual out-of-band “paid” states and nonqualifying credits. Convert processor **minor units** to micros with the provider currency exponent. Record invoice and refund state separately. A first positive eligible invoice per merchant customer establishes a first payer; renewals never create a second acquisition. Require adequate historical backfill or a merchant-provided first-paid date to distinguish first-ever from first-seen.
4. Attribute each first payer to the last eligible consented Google touch **before** payment within the configured lookback (pilot example: 30 days). Break timestamp ties by stable ID. Group by the touch’s campaign and account-local interaction day. Unmatched, direct, ambiguous, pre-history, missing-campaign and cross-currency records get explicit buckets. Search-term CSVs cannot establish individual buyer-to-query identity. Display campaign-level paid CAC only where the campaign attribution is present.
5. Define an immutable “acquired gross” count from first eligible settled payment, plus net revenue/refunds and a separate retained-payer metric. Partial refunds reduce net revenue; full refunds leave the gross acquisition history and reduce retained count under the declared policy. Recompute on earlier eligible invoices discovered during backfill. Use an as-of snapshot for any reported historical metric. If B offers historical replay, store the actual frozen paid totals or bitemporal invoice/touch revisions; the latest mutable invoice row alone cannot answer a historical query.
6. For `acquisition-summary`, return `matched_eligible_first_payers / all_eligible_first_payers` within a clearly labeled payment-date window as an attribution-coverage diagnostic. Separately report campaign CAC on an interaction-date cohort using full campaign cost and distinct attributed first payers. Record both windows. Low match coverage can inflate apparent campaign CAC. When vintage snapshots are unavailable, serve latest-view data only and return `422 as_of_unavailable` for unsupported historical requests.

**Optional ad feedback.** For a new implementation in November 2026, design offline conversion upload around Google’s **Data Manager API**. New adopters were directed there beginning 15 June 2026. Configure separate authorization for delivery, grant/verify the supported destination, ensure consent and permitted identifiers, test with `validateOnly`, send stable transaction identifiers with conversion time and currency, and poll asynchronous request status. Persist diagnostics, retries, adjustments/retractions and consent changes. Show “accepted for processing” separately from successful processing and attribution. A merchant can enable reporting without enabling outbound delivery. [Google migration notice](https://developers.google.com/google-ads/api/docs/conversions/upload-offline) · [Offline conversions and diagnostics](https://developers.google.com/data-manager/api/devguides/events/google-ads/offline)

**Subscription and digest behavior.** Hosted checkout uses a server-side plan-to-price map. Precreate the workspace’s Stripe billing customer and bind checkout to it. Persist its mapping before redirecting. Reconcile entitlements from verified webhook/current subscription state. Entitlement example: sample/free gets one audit, monitor gets scheduled updates and weekly email. Enforce limits in a transaction when work is accepted, release reservations on system failure, and send payment recovery to the hosted portal. Compute usage from persisted audit rows with a workspace lock for this initial scale. On cancellation allow access through the paid period under the chosen policy, then return to free. A scheduler checks verified recipient, opt-in, plan entitlement, local weekday/hour and daylight-saving transitions, and enqueues one digest per workspace/local week. Emails contain a private report link and summary; sensitive raw queries stay in the authenticated app.

## 11. Budget simulator and evaluation

**Ship two levels.** A static sensitivity view can run with explicit user assumptions: `expected trials = budget / assumed CPC × assumed trial CVR`. If ₹5,000 buys clicks at ₹10 and 5% convert, the scenario gives 25 expected trials. At a 3% CVR it gives 15. State the assumptions beside the result. Active budget recommendations need evidence about what happens to the **next** rupee. Historical average CPA alone cannot establish that.

**Model inputs.** Use mature campaign-day spend, clicks, known outcomes, comparable targeting, a stable attribution definition, current allocation, caps/floors and an explicit reserve. Exclude or lock campaigns with shared budgets unless the shared budget is modeled as one decision unit. Separate brand and non-brand. Track changes in bids, creative, promotions, site outages and search demand. When budgets seldom varied, marginal response is weakly identified. Keep the baseline and invite a consented, small controlled experiment.

**Candidate response curves.** With suitable independent budget variation, estimate the expected outcome at successive spend levels. Smooth noisy rates across comparable cohorts and fit a monotone, concave piecewise-linear curve per campaign (nonnegative, decreasing marginal slopes). Keep supported spend ranges. Use blocked time holdouts and bootstrap whole weeks across campaigns together to preserve day/auction shocks. Record training cutoff. A holdout that predicts well still needs a controlled allocation test to demonstrate incremental lift.

**Optimization problem.** Choose spend `bᵢ` to maximize `Σ fᵢ(bᵢ)`, subject to `Σ bᵢ ≤ cap − reserve`, floors ≤ `bᵢ` ≤ ceilings, locked allocations, and user-defined movement bounds around the baseline (example ±10%). Start at mandatory floors including locks. Each optional segment has capacity and expected marginal conversions per currency unit. For independent concave curves with one shared cap, repeatedly fund the best available marginal segment. This is exact for divisible spend under these stated constraints. Additional coupled constraints or discrete choices need an LP or mixed-integer solver. If floors exceed the cap, return `infeasible` with the minimum feasible budget. If there is no supported destination for the remaining budget, return it as unallocated.

**Native allocator.** Build from the repository root in a virtual environment with Python 3.10+, Python development headers and a C++20 compiler. The package uses scikit-build-core and CMake. Install the built wheel in the worker environment for scenario jobs.

```bash
python -m pip install ./core
python -m unittest discover -s core/tests
```

Call `adyield_core.allocate(cap, reserve, floors, segments)` with the same arguments as the reference below. Use string campaign IDs and nonnegative signed 64-bit whole units. C++ orders and funds blocks using Python Decimal comparisons for exact slope ordering. Equal slopes use campaign ID then original block order. The result contains campaign allocations, unallocated units and reserve. The caller must keep the current plan when historical variation cannot support the slopes. The allocator alone cannot infer lift.

**Runnable allocation example.** The following Python uses integer budget units (e.g. whole rupees), tuples of optional capacity and marginal outcome per unit, and a fixed reserve. Curves are incremental **above each campaign’s floor**. The caller encodes a locked campaign as its current spend floor and zero optional capacity. Input slopes in this demo are supplied assumptions, not learned effects.

```python
from decimal import Decimal


def allocate(cap, reserve, floors, segments):
    if set(floors) != set(segments):
        raise ValueError("Campaign sets differ")
    amounts = [cap, reserve, *floors.values()]
    if any(type(x) is not int or x < 0 for x in amounts):
        raise ValueError("Budgets must be nonnegative whole units")
    free = cap - reserve - sum(floors.values())
    if free < 0:
        raise ValueError("Infeasible reserve and floors")
    allocation, options = dict(floors), []
    for campaign, blocks in segments.items():
        previous = Decimal("Infinity")
        for position, (capacity, value) in enumerate(blocks):
            slope = Decimal(str(value))
            if type(capacity) is not int or capacity < 0:
                raise ValueError("Invalid capacity")
            if not slope.is_finite() or slope < 0 or slope > previous:
                raise ValueError("Expected finite nonincreasing nonnegative slopes")
            previous = slope
            if slope > 0 and capacity:
                options.append((-slope, campaign, position, capacity))
    for _, campaign, _, capacity in sorted(options):
        if free == 0:
            break
        added = min(free, capacity)
        allocation[campaign] += added
        free -= added
    return allocation, free, reserve


if __name__ == "__main__":
    result = allocate(5000, 500, {"brand": 1000, "design": 1500},
                      {"brand": [(1000, "0.004")],
                       "design": [(1000, "0.008"), (1000, "0.002")]})
    assert result == ({"brand": 2000, "design": 2500}, 0, 500)
    print(result)
```

**What the app displays.** A scenario records current and proposed spend, reserve, unused capacity, expected outcomes at both allocations, an interval for their difference and reasons for each movement. For a frozen proposal and baseline, run both against the same joint bootstrap draws and summarize paired differences (e.g. 5th/50th/95th percentiles). Report whether the interval captures model uncertainty only or includes future outcome noise. Avoid selecting and evaluating the allocation on the same data. When the interval is wide, show “Current data supports keeping the present allocation.” Keep absolute outcomes unavailable if curves supply only incremental slopes without a baseline estimate.

| Improvement | Data dependency | Evaluation before release |
|---|---|---|
| Per-account lag | Reliable interaction and first-event timestamps | Compare early findings with later mature outcomes; count false alarms prevented. |
| Better intent ranking | Founder judgments with dismiss reasons and product contexts | Held-out-account exact-negative precision, recall at top five and abstention, compared with rules. |
| Campaign shrinkage | Verified binary outcomes and mature comparable cohorts | Out-of-time log loss, interval calibration and sensitivity to priors versus pooled/raw rates. |
| Response curves and allocation | Several comparable spend levels or controlled variation | Test held-out forecast error against unchanged allocation/rolling mean; prospective controlled lift at fixed spend. |
| Adaptive allocation | Sufficient traffic, timely outcomes, explicit experimental budget | Consider a constrained bandit only after delayed-feedback evaluation and safe exploration limits. |

## 12. Operations, privacy and costs

**Deployment.** A small first deployment needs a static web frontend, one API process, one background worker, managed PostgreSQL and private object storage. Use a single region initially. Run DB migrations as a release job under a dedicated schema owner. Use a separate runtime user for API/worker, inject provider secrets from a managed store, and use independent staging/provider test credentials. Put error reporting and health checks in the first deploy. Kubernetes, a vector database and a standalone ML serving stack add no required capability to release A.

| Component | Production controls | What to observe |
|---|---|---|
| API | Tenant scoping, verification on each object, per-user/workspace quotas, bounded pagination, request IDs | Latency, 4xx by stable code, 5xx, stale revision conflicts. |
| File ingestion | Generated object keys, restricted private bucket, size/row/cell-length bounds, allowlisted formats, streaming, short raw retention | Parse failures by source/header, rows/sec, bytes per user, quarantined imports. |
| PostgreSQL | TLS, backups, point-in-time recovery where supported, connection pool, versioned migrations, forced row policies | Connection exhaustion, slow queries, locks, relation growth and last successful restore drill. |
| Workers | Lease heartbeat, retry cap, idempotent database commit, bounded concurrency, provider-specific concurrency cap | Oldest runnable job, queue depth, retry reasons, stale leases, sync lag. |
| Analytics and email | Consent-aware collection, verified recipients, unsubscribe, omit raw queries/customer identifiers from telemetry | Activation, second-audit rate, accepted/dismissed reasons, delivery and unsubscribe rates. |
| Model integrations | Per-workspace opt-in and budget cap, structured output, timeout, input redaction, fallback | Cost/1,000 terms, abstentions, latency and precision by customer segment. |

**Proposed operating targets.** On a declared staging machine, benchmark a 10,000-row import and audit. Initial targets: enqueue p95 under 500 ms, audit ready in under 60 seconds at p95, and first screen usable within two seconds after the report is ready. Record machine size, concurrent jobs and test distribution. Alert if a queue is stalled over 10 minutes, a daily sync is over 36 hours stale, or provider errors spike. Sample routine telemetry; never include raw search terms, API tokens, card data or click identifiers in logs.

**Data lifecycle.** Example product policy for the pilot: purge draft/failed raw files after 24 hours and successfully processed raw files after seven days. Keep derived facts/review history 90 days by default; run a daily deletion worker. Document separate backup expiry, for example 30 days after removal from primary storage. Set a shorter retention for click IDs consistent with purpose and attribution needs. Withdrawal blocks future matching and pending delivery, and triggers deletion/adjustment workflows as applicable. Limit access to the merchant’s own account. Publish retention periods that match the deployed settings. [OWASP file upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) · [OWASP REST security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)

**Failure playbook.** If a report doubles spend, disable publication of its source/mapping version, compare campaign total against distinct backing facts, and re-run from an immutable import. If Google revokes access, stop retries, surface reconnect, preserve last-success date. If a payment webhook is delayed, reconcile by invoice ID and replay through the same inbox path. If a model or rule is faulty, disable its feature flag; a corrected version generates a new audit referencing the old run in its log. For a data deletion, mark the workspace as deleting, block authorization and new jobs, drain existing leases, remove credentials and objects, then purge database rows. Validate backup restore and replay of deletion receipts in staging.

**Budget the startup.** Build a per-workspace cost model: fixed hosting share + database storage + raw storage × retention + worker CPU-minutes + provider/API usage + email + support minutes + payment fees. Calculate it from usage events every month. A workspace with 100,000 rows and many unique queries can cost far more than one with 1,000 rows; cap input size and optional classification before selling a flat plan. Present quotes from chosen vendors when deploying. Benchmarking the pilot workload is more informative than assuming a static cloud bill.

### Production HTTP adapter example

This FastAPI route implements the stateless planner in section 9. With `fastapi`, `pydantic>=2` and `uvicorn` installed, save it as `planner_api.py` and run `uvicorn planner_api:app --reload` from that directory. The public edge rate-limits this route. In a full service place the arithmetic in `domain/economics.py` and import it from the route. Floors round down conservatively to one micro of currency.

```python
import re
from decimal import Decimal, ROUND_FLOOR
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, field_validator

app = FastAPI(title="AdYield")


class PlannerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    price_micros: str
    gross_margin: Decimal = Field(ge=0, le=1)
    payback_months: Decimal = Field(gt=0, le=120)
    other_cac_micros: str
    trial_to_paid: Decimal | None = Field(default=None, ge=0, le=1)

    @field_validator("price_micros", "other_cac_micros")
    @classmethod
    def valid_money(cls, value, info):
        if re.fullmatch(r"(0|[1-9][0-9]{0,14})", value) is None:
            raise ValueError("Expected an integer micros string of up to 15 digits")
        if info.field_name == "price_micros" and value == "0":
            raise ValueError("Price must be positive")
        return value


@app.post("/v1/planner")
def plan(data: PlannerInput):
    ceiling = (Decimal(data.price_micros) * data.gross_margin * data.payback_months
               - Decimal(data.other_cac_micros))
    ceiling = ceiling.to_integral_value(rounding=ROUND_FLOOR)
    if ceiling <= 0:
        return {"paid_ceiling_micros": "0", "trial_target_micros": None,
                "reason": "no_positive_ad_allowance"}
    trial = None if data.trial_to_paid is None else str(int(
        (ceiling * data.trial_to_paid).to_integral_value(rounding=ROUND_FLOOR)))
    return {"paid_ceiling_micros": str(int(ceiling)), "trial_target_micros": trial,
            "reason": None}
```

Post `{"price_micros":"1000000000","gross_margin":"0.8","payback_months":"3","other_cac_micros":"400000000","trial_to_paid":"0.1"}`. Expect `paid_ceiling_micros="2000000000"` and `trial_target_micros="200000000"`. A missing trial-to-paid rate leaves the trial target null. Treat a zero trial target as an unavailable acquisition budget for that goal. The deployed API adds the common validation-error envelope around FastAPI's default error response.

## 13. Build tickets, tests and release gates

**First local run.** Copy the Python engine and terms fixture from section 7 into the same folder. Run `python3 audit_demo.py terms.csv`. Next create a clean PostgreSQL database for development, apply migration 001, and seed one user, workspace, member, goal, import, and the six term/campaign-day fixture rows. Wrap the reference domain output in an audit job. Add one React page that calls `GET A`, renders the ₹600 finding and downloads the approved row. This order produces a demo that exercises the intended buying decision.

**Extract the examples directly from this Markdown file.** Run the following from the folder containing this document. It creates a new `adyield-starter` directory and stops if that directory already exists. The audit, tests and budget demo use only the Python standard library.

```bash
python3 - <<'PY'
import re
from pathlib import Path

guide = Path("AdYield-Founder-and-Engineering-Blueprint.md").read_text(encoding="utf-8")
fence = chr(96) * 3
blocks = re.findall(r"^" + fence + r"(\w+)\n(.*?)^" + fence + r"$", guide, re.M | re.S)
files = {
    "python": ["audit_demo.py", "allocation_demo.py", "planner_api.py", "test_audit.py"],
    "csv": ["terms.csv", "campaigns.csv"],
    "sql": ["001_core.sql", "002_integrations.sql"],
}
out = Path("adyield-starter")
out.mkdir(exist_ok=False)
for language, names in files.items():
    snippets = [body for tag, body in blocks if tag == language]
    assert len(snippets) >= len(names)
    for name, body in zip(names, snippets):
        (out / name).write_text(body, encoding="utf-8")
PY
cd adyield-starter
python3 audit_demo.py terms.csv
python3 -m unittest test_audit
python3 allocation_demo.py
```

For database work, point `DATABASE_URL` at a new, empty PostgreSQL development database and run `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -1 -f 001_core.sql -f 002_integrations.sql`. Configure the production RLS migration and dedicated roles before onboarding a second tenant. For a web prototype, expose `DATABASE_URL`, the identity issuer/audience, the frontend origin, a private bucket and the secret-manager namespace as server configuration. The browser needs only the public identity settings and application API URL.

**Sizing the implementation.** For N input rows and G distinct scoped terms, the reference engine takes O(N + G log G) time for bounded phrase lists and query lengths. The example keeps O(N) rows in memory. A production worker can stream imports to staging and group in SQL, or maintain O(G) accumulators plus evidence IDs persisted in the database. The allocator sorts S optional segments in O(S log S) time and O(S) space. Benchmark with repeated queries, all-unique queries, long strings and a maximum-size file; these stress different resources.

The following dependency-free regression file uses the same `terms.csv`. Save it as `test_audit.py` beside `audit_demo.py` and run `python3 -m unittest test_audit`.

```python
import csv
import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path
from audit_demo import Goal, audit


class AuditTest(unittest.TestCase):
    def setUp(self):
        with Path(__file__).with_name("terms.csv").open(newline="", encoding="utf-8") as src:
            self.rows = list(csv.DictReader(src))
        self.goal = Goal(200_000_000, 14, "binary_verified", True)

    def run_audit(self, rows=None, goal=None):
        return audit(self.rows if rows is None else rows, goal or self.goal, date(2026, 11, 29))

    def test_golden(self):
        report = self.run_audit()
        self.assertEqual(report["under_review_micros"], "600000000")
        self.assertEqual(report["visible_pending_micros"], "80000000")
        self.assertEqual(report["known_mature_events"], "14")
        self.assertEqual(len(report["findings"]), 1)
        self.assertAlmostEqual(report["findings"][0]["p_zero_at_target"], .95 ** 60)

    def test_fractional_credit(self):
        self.rows[0]["events"] = "0.5"
        report = self.run_audit(goal=replace(self.goal, mode="action_credit"))
        self.assertEqual(report["under_review_micros"], "0")
        with self.assertRaises(ValueError):
            self.run_audit()

    def test_protection_and_unknown_tracking(self):
        goal = replace(self.goal, protected=("invoice software careers",))
        self.assertEqual(self.run_audit(goal=goal)["findings"], [])
        self.assertEqual(self.run_audit(goal=replace(self.goal, tracking_verified=False))["findings"], [])

    def test_duplicate_and_unknown_event(self):
        with self.assertRaises(ValueError):
            self.run_audit(self.rows + [self.rows[0]])
        self.rows[0]["events"] = ""
        self.assertEqual(self.run_audit()["findings"], [])
```

| Ticket | Build and dependency | Acceptance |
|---|---|---|
| 01 · Validate the offer | Interview/export script and redacted manual audit. | Log objections, usefulness and willingness to pay against section 1 gates. |
| 02 · Domain core | Units, economics, goal version, normalization, cutoff, reference engine. | Golden fixture and edge cases run before any UI. |
| 03 · Data foundation | Migration 001, identity mapping, workspace membership, tenant isolation and seed. | A second workspace cannot access rows or create a cross-workspace relationship. |
| 04 · Import boundary | Draft, file slots, mapping preview, commit and leased worker. | Invalid row yields row-number diagnosis. Exact replay is idempotent. Two overlapping snapshots stay separate. |
| 05 · Findings | Audit publication, scope checks, deduplicated totals, evidence links and rankings. | ₹2,000/₹2,500 coverage and one ₹600 item; terms-only case reports unknown coverage. |
| 06 · Founder UI | Onboarding, dashboard, detail, accept/dismiss, manual export. | A founder completes upload → adjudication → export without a walkthrough. |
| 07 · Private pilot | Deploy, restore test, metrics, pricing experiment, deletion and support workflow. | A trial user can delete data and finish a second audit; record the support time. |
| 08 · Google monitoring | Cloud/OAuth setup, action-segmented queries, refresh, scope reconciliation and digest. | Pilot snapshot matches a comparable UI export within declared rounding; reconnect and retry work. |
| 09 · Customer revenue | Merchant touches, separate Stripe revenue inbox, first-payer dedupe and attribution summary. | Trial/renewal/refund/unmatched/out-of-order fixtures yield the defined metrics. |
| 10 · Monetization | Hosted checkout, billing inbox, entitlement enforcement and portal. | Duplicate events and checkout abandonment do not grant accidental access. |
| 11 · Budget scenarios | Baseline, sample-size gate, marginal curves, allocator and uncertainty UI. | Satisfies every constraint; sparse inputs abstain; compare prospectively against current allocation. |

**Suggested solo schedule.** Week 1: manual audits, fixtures and domain code. Week 2: imports, migrations and jobs. Week 3: report UI, decisions, scoped CSV export and instrumentation. Week 4: onboard pilot users and fix the top workflow failure. Plan B/C after learning whether founders run a second audit. Provider access and merchant availability can change calendar time independently of engineering effort.

| Test suite | Required cases |
|---|---|
| Parser and accounting | Quoted comma/newline, UTF-16 BOM, locale ambiguity, subtotal row, missing day, missing clicks, zero denominator, fractional credit, nonfinite number, out-of-window fact, same query in two ad groups, identical costs on distinct rows. |
| Time and quality | Account-local midnight, cutoff equality, all-recent data, missing events vs actual zero, all-zero tracking diagnostic, changed goal, scoped totals below visible sum, partial coverage. |
| Authorization | Every read/write scoped by workspace, editor restrictions, unknown object returns 404, expired token, cross-tenant file/export, forged tenant field ignored/rejected, runtime role subject to RLS. |
| Worker resilience | Parallel commit, lost response after a commit, worker crash before/after publication, lease expiry and stale worker completion, transient provider failure, exhausted retry, job replay. |
| Decisions | Protected phrase, case/spacing normalization, approved exact scope, accepted after newer evidence, simultaneous reviews, reopened/reversed action, duplicate selected IDs, CSV formula/control characters. |
| Payments | Duplicate event and duplicate economic invoice, out-of-order invoice and refund, zero-value start, actual first paid, second renewal, full/partial refund, first-ever uncertainty, unmatched click, consent withdrawal, currency mismatch. |
| Simulator | Zero budget, floors over cap, all locked, all slopes zero, ties, unsupported spend range, nonconcave input, low-sample gate and comparison with exhaustive enumeration on tiny integer examples. |
| End to end | Fresh user → goal → import → preview → commit → audit → review → export; re-open saved audit after new imports; delayed conversion changes next audit only. |

**How to measure product benefit.** Record timestamped accepted, exported and founder-confirmed applied decisions. At a predeclared follow-up interval, compare comparable mature periods for spend, conversions and paid CAC; label this an observational change. For a savings or lift claim, predefine a controlled test, exposure scope, fixed budget, primary outcome, measurement lag and stopping rule. A drop in spend alone can result from reduced demand or lost good traffic. Track unintended loss of relevant queries and review false positives with founders.

**Definition of done for the first sellable release.** An owner can go from their own CSV to an accurately labeled report, inspect the rows supporting a recommendation, reject a bad suggestion, and export a scoped exact negative. Another tenant cannot see it. Reimporting an updated export produces a new reproducible report. A founder can explain in their own words the difference between ₹600 reviewed and ₹600 saved. Those are the acceptance conditions to put in the first release issue.

**Verification of the material in this guide.** The starter extraction, audit CLI, four audit regression tests and allocation demo ran successfully. The allocator was also checked across 125 generated small cases against exhaustive search or expected infeasibility. The planner arithmetic was checked for the worked example, missing trial rate and zero allowance. Both schema blocks were loaded in an in-memory SQLite relational smoke test covering foreign keys, tenant isolation of evidence links and the under-review aggregation. PostgreSQL-specific RLS, lock/lease behavior, the FastAPI HTTP runtime, OAuth, hosted billing and provider delivery still need the integration tests above in the deployment environment.

## 14. Technical references

Provider behavior was checked on 29 November 2026. Keep provider configuration behind adapters so release upgrades do not change historical reports.

| Implementation question | Primary reference |
|---|---|
| Which searches can an account see, and what will an exclusion match? | [Google search terms](https://support.google.com/google-ads/answer/2472708?hl=en) · [Negative keyword behavior](https://support.google.com/google-ads/answer/2453972?hl=en) |
| How do time windows and reporting dates affect counts? | [Conversion windows](https://support.google.com/google-ads/answer/3123169?hl=en) · [Data discrepancies and date basis](https://support.google.com/google-ads/answer/7457111?hl=en) |
| How does a new app obtain reporting access? | [Cloud project access changes](https://developers.google.com/google-ads/api/docs/api-policy/developer-token) · [Access levels](https://developers.google.com/google-ads/api/docs/api-policy/access-levels) · [OAuth](https://developers.google.com/google-ads/api/docs/oauth/overview) |
| How are reporting queries and offline sends implemented? | [GAQL](https://developers.google.com/google-ads/api/docs/query/overview) · [Search term field compatibility](https://developers.google.com/google-ads/api/fields/v26/search_term_view) · [Data Manager offline events](https://developers.google.com/data-manager/api/devguides/events/google-ads/offline) |
| Which payment events and amounts must be reconciled? | [Stripe event delivery](https://docs.stripe.com/webhooks) · [Subscription events](https://docs.stripe.com/billing/subscriptions/webhooks) · [Refunds](https://docs.stripe.com/refunds) · [Currency units](https://docs.stripe.com/currencies) |
| Which numerical and database primitives implement the design? | [Beta distribution](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.beta.html) · [Constrained linear programming](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html) · [PostgreSQL row-level security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) |
