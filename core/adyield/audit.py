"""Single-account, single-event audits of canonical daily search reports."""
import csv
import hashlib
import io
import json
import re
import unicodedata
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from decimal import Decimal, localcontext
from pathlib import Path

from adyield_core import binary_evidence, review_reasons

RULE_VERSION = "audit-1"
MAX = 2**63 - 1
LIMIT = 10 * 1024 * 1024


@dataclass(frozen=True)
class Goal:
    target_micros: int
    lag_days: int
    mode: str = "action_credit"
    tracking_verified: bool = False
    protected: tuple[str, ...] = ("free trial",)
    unrelated: tuple[str, ...] = ()
    event: str = "conversion"
    currency: str = "INR"


def canonical(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def tokens(text):
    return re.findall(r"[^\W_]+", canonical(text))


def matches(query, phrases):
    words = tokens(query)
    return any(needle and any(words[i:i + len(needle)] == needle
                              for i in range(len(words) - len(needle) + 1))
               for needle in map(tokens, phrases))


def read_csv(path, campaigns=False):
    with Path(path).open("rb") as src:
        data = src.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("File exceeds 10 MiB")
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    text = data.decode(encoding)
    delimiter = "\t" if "\t" in text.partition("\n")[0] else ","
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    names = reader.fieldnames or []
    required = {"day", "campaign_id", "clicks", "cost_micros", "events"}
    if not campaigns:
        required.update(("query", "ad_group_id"))
    if len(set(names)) != len(names) or not required.issubset(names) or "cost" in names:
        raise ValueError("Expected unique canonical headers with cost_micros and no cost column")
    if campaigns and {"query", "ad_group_id"}.intersection(names):
        raise ValueError("Expected campaign totals, received term columns")
    rows = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"row {reader.line_num}: wrong number of fields")
        rows.append(row)
        if len(rows) > 100_000:
            raise ValueError("Too many records")
    if not rows:
        raise ValueError("Expected at least one data row")
    return rows


def integer(text):
    if not re.fullmatch(r"[0-9]{1,19}", text) or int(text) > MAX:
        raise ValueError("expected nonnegative signed 64-bit integer")
    return int(text)


def facts(rows, goal, as_of, campaigns=False):
    seen = set()
    for index, row in enumerate(rows, 2):
        try:
            day = date.fromisoformat(row["day"])
            if day.isoformat() != row["day"] or day > as_of:
                raise ValueError("expected ISO day on or before audit date")
            key = (day, row["campaign_id"])
            if not campaigns:
                key += (row["ad_group_id"], canonical(row["query"]))
            if any(not v.strip() or v.strip() != v for v in key[1:]) or key in seen:
                raise ValueError("empty or padded ID, empty query or duplicate fact")
            seen.add(key)
            cost, clicks = integer(row["cost_micros"]), integer(row["clicks"])
            if row.get("impressions") and clicks > integer(row["impressions"]):
                raise ValueError("clicks exceed impressions")
            raw = row["events"].strip()
            if raw and not re.fullmatch(r"[0-9]{1,19}(?:\.[0-9]{1,18})?", raw):
                raise ValueError("invalid event credit")
            event = Decimal(raw) if raw else None
            if event is not None and goal.mode == "binary_verified" and (event % 1 or event > clicks):
                raise ValueError("non-binary event data")
        except (KeyError, ValueError) as exc:
            kind = "campaign" if campaigns else "term"
            raise ValueError(f"{kind} row {index}: {exc}") from exc
        yield key, cost, clicks, event, row.get("query")


@dataclass
class Group:
    cost: int = 0
    clicks: int = 0
    events: Decimal = Decimal(0)
    missing: bool = False
    conflict: bool = False
    spellings: set = field(default_factory=set)
    days: list = field(default_factory=list)


def coverage(totals, daily, goal, as_of, cutoff, visible):
    if totals is None:
        return "unknown", None, None
    covered = set()
    denominator = 0
    mismatch = False
    for key, cost, clicks, _, _ in facts(totals, goal, as_of, campaigns=True):
        covered.add(key)
        if key in daily:
            spend, count = daily[key]
            mismatch |= spend > cost or count > clicks
        if key[0] <= cutoff:
            denominator += cost
    if mismatch:
        return "scope_mismatch", None, None
    if daily.keys() - covered:
        return "incomplete", None, None
    if not denominator:
        return "zero_campaign_spend", None, "0"
    return "complete", str(Decimal(visible) / denominator), str(denominator)


def safe_cell(value):
    return (bool(value.strip()) and value.lstrip()[0] not in "=+-@"
            and not any(unicodedata.category(c) in ("Cc", "Cf") for c in value))


def audit(rows, goal, as_of, totals=None):
    if (type(goal.target_micros) is not int or not 0 < goal.target_micros <= MAX
            or type(goal.lag_days) is not int or not 0 <= goal.lag_days < as_of.toordinal()
            or goal.mode not in {"unknown", "action_credit", "binary_verified"}
            or type(goal.tracking_verified) is not bool or not goal.event.strip()
            or not re.fullmatch("[A-Z]{3}", goal.currency)):
        raise ValueError("Invalid goal")
    if not rows or len(rows) + len(totals or []) > 100_000:
        raise ValueError("Expected terms and at most 100,000 total records")
    # At most 19 integral + 18 fractional digits and 100,000 rows.
    with localcontext() as ctx:
        ctx.prec = 48
        return _audit(rows, goal, as_of, totals)


def _audit(rows, goal, as_of, totals):
    cutoff = as_of - timedelta(days=goal.lag_days)
    daily = defaultdict(lambda: [0, 0])
    groups = defaultdict(Group)
    visible = pending = missing = 0
    mature_clicks = pending_clicks = pending_missing = 0
    known = pending_events = Decimal(0)
    for key, cost, clicks, event, original in facts(rows, goal, as_of):
        daily[key[:2]][0] += cost
        daily[key[:2]][1] += clicks
        group = groups[key[1:]]
        group.spellings.add(original)
        if key[0] > cutoff:
            pending += cost
            pending_clicks += clicks
            if event is None:
                pending_missing += 1
            else:
                pending_events += event
            group.conflict |= event is None or event > 0
            continue
        visible += cost
        mature_clicks += clicks
        group.cost += cost
        group.clicks += clicks
        group.days.append(key[0].isoformat())
        if event is None:
            group.missing = True
            missing += 1
        else:
            known += event
            group.events += event
    status, share, denominator = coverage(totals, daily, goal, as_of, cutoff, visible)
    warnings = []
    if status != "complete":
        warnings.append("coverage_" + status)
    if not known and visible:
        warnings.append("review_tracking_all_zero_or_missing")
    if missing:
        warnings.append("missing_mature_credit")
    if not goal.tracking_verified or goal.mode == "unknown":
        warnings.append("tracking_or_goal_unverified")

    settings = dict(asdict(goal), target_micros=str(goal.target_micros))
    inputs = [RULE_VERSION, settings, str(as_of), rows, totals]
    snapshot = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    findings = []
    if goal.tracking_verified and goal.mode != "unknown" and status != "scope_mismatch":
        for (campaign, ad_group, query), g in groups.items():
            if not g.days or g.missing or matches(query, goal.protected):
                continue
            eligible = not g.conflict and matches(query, goal.unrelated)
            reasons = review_reasons(g.cost, goal.target_micros, str(g.events), eligible)
            if not reasons:
                continue
            probability = None
            if goal.mode == "binary_verified" and not g.events:
                evidence = binary_evidence(g.cost, g.clicks, 0, goal.target_micros,
                                           binary_verified=True)
                probability = evidence["p_zero_at_target"]
                if evidence["reason"] and g.clicks:
                    reasons.append(evidence["reason"])
            finding = dict(campaign=campaign, ad_group=ad_group, query=query,
                           spellings=sorted(g.spellings), days=sorted(g.days),
                           action="inspect", reasons=reasons, clicks=g.clicks,
                           events=format(g.events, "f"), cost_micros=str(g.cost),
                           p_zero_at_target=probability)
            if ("business_intent_mismatch" in reasons and len(g.spellings) == 1
                    and all(map(safe_cell, (campaign, ad_group, *g.spellings)))):
                finding["action"] = "review_exact_negative"
                payload = json.dumps([snapshot, finding], sort_keys=True).encode()
                finding["approval_id"] = hashlib.sha256(payload).hexdigest()[:24]
            findings.append(finding)
    findings.sort(key=lambda f: (-int(f["cost_micros"]), f["campaign"], f["ad_group"], f["query"]))
    return dict(as_of=str(as_of), cutoff=str(cutoff), goal=settings, snapshot=snapshot,
                rule_version=RULE_VERSION, mature_clicks=mature_clicks, pending_clicks=pending_clicks,
                known_pending_events=format(pending_events, "f"), missing_pending_rows=pending_missing,
                visible_mature_micros=str(visible), visible_pending_micros=str(pending),
                known_mature_events=format(known, "f"), missing_mature_rows=missing,
                campaign_mature_micros=denominator, coverage=share, coverage_status=status,
                under_review_micros=str(sum(int(f["cost_micros"]) for f in findings)),
                findings=findings, warnings=warnings)


def export_csv(report, approvals, path):
    eligible = {f["approval_id"]: f for f in report["findings"] if "approval_id" in f}
    if not approvals or len(set(approvals)) != len(approvals) or set(approvals) - eligible.keys():
        raise ValueError("Expected distinct current approval IDs from this audit")
    with Path(path).open("x", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("campaign_id", "ad_group_id", "negative_keyword", "match_type"))
        for code in approvals:
            f = eligible[code]
            writer.writerow((f["campaign"], f["ad_group"], f["spellings"][0], "exact"))
