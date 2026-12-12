import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  ChartNoAxesCombined,
  ChevronRight,
  CirclePlay,
  Download,
  FileUp,
  ListChecks,
  LockKeyhole,
  Plus,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  History,
  Menu,
  X,
} from "lucide-react";
import "./landing.css";

export function Logo() {
  return (
    <a className="logo" href="/">
      <i />
      <i />
      <i />
      AdYield
    </a>
  );
}
function Actions() {
  return (
    <div className="launch">
      <a className="go" href="/?view=new">
        Start an audit <ArrowRight />
      </a>
      <a className="try" href="/?view=sample">
        <CirclePlay />
        Explore sample
      </a>
    </div>
  );
}
type Sample = {
  daily: { day: string; other: string; review: string }[];
  findings: {
    query: string;
    cost_micros: string;
    clicks: number;
    events: string;
  }[];
  visible_mature_micros: string;
  under_review_micros: string;
};
const inr = (micros: string | number) =>
  "₹" + (Number(micros) / 1e6).toLocaleString("en-IN");
function Preview() {
  const [report, setReport] = useState<Sample>();
  const [failed, fail] = useState(false);
  const [point, select] = useState(10);
  useEffect(() => {
    fetch("/api/audits/demo")
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(setReport)
      .catch(() => fail(true));
  }, []);
  if (!report)
    return (
      <div className="preview" role="status">
        {failed
          ? "Sample unavailable. Check that the local server is running."
          : "Loading sample audit…"}
      </div>
    );
  const term = report.findings.find(
    (f) => f.query === "invoice software jobs",
  )!;
  const values = report.daily.map((d) => Number(d.other) + Number(d.review));
  const points = values.map((v, i) => ({
    x: (460 * i) / (values.length - 1),
    y: 148 - (v / 2400000000) * 144,
  }));
  const line = points
    .map(({ x, y }, i) => {
      if (!i) return "M0 " + y;
      const last = points[i - 1],
        mid = (x + last.x) / 2;
      return "C" + mid + " " + last.y + " " + mid + " " + y + " " + x + " " + y;
    })
    .join(" ");
  const pct = (point / (values.length - 1)) * 100;
  return (
    <div className="preview">
      <div className="row">
        <strong>Spend overview</strong>
        <span className="sampleTag">Sample audit</span>
      </div>
      <div className="totals">
        <div>
          <small>Mature spend</small>
          <b>{inr(report.visible_mature_micros)}</b>
        </div>
        <div>
          <small>Under review</small>
          <b>{inr(report.under_review_micros)}</b>
        </div>
        <div>
          <small>Flagged terms</small>
          <b>{report.findings.length}</b>
        </div>
      </div>
      <div
        className="trend"
        onPointerMove={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          select(
            Math.max(
              0,
              Math.min(
                values.length - 1,
                Math.round(
                  ((e.clientX - box.left) / box.width) * (values.length - 1),
                ),
              ),
            ),
          );
        }}
      >
        <svg
          viewBox="0 0 460 150"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
              <stop stopColor="#396bff" stopOpacity=".28" />
              <stop offset="1" stopColor="#396bff" stopOpacity=".015" />
            </linearGradient>
          </defs>
          {[4, 52, 100, 148].map((y) => (
            <path
              key={y}
              d={"M0 " + y + "h460"}
              stroke="#dbe3f4"
              strokeDasharray="4 4"
            />
          ))}
          <path d={line + " L460 148H0Z"} fill="url(#fill)" />
          <path
            d={line}
            fill="none"
            stroke="#305ff1"
            strokeWidth="3"
            vectorEffect="non-scaling-stroke"
          />
        </svg>
        <div
          className="marker"
          style={{ left: pct + "%", top: points[point].y / 1.5 + "%" }}
        >
          <span
            style={{
              transform:
                "translateX(" + (pct > 86 ? -90 : pct < 14 ? -8 : -50) + "%)",
            }}
          >
            {point + 1} Nov · {inr(values[point])}
          </span>
        </div>
        <input
          aria-label="Daily mature spend in November"
          aria-valuetext={point + 1 + " November, " + inr(values[point])}
          type="range"
          min={0}
          max={values.length - 1}
          value={point}
          onChange={(e) => select(Number(e.target.value))}
        />
      </div>
      <div className="axis">
        {[1, 4, 7, 10, 14].map((n) => (
          <span key={n}>{n} Nov</span>
        ))}
      </div>
      <a href="/?view=example" className="exampleTerm">
        <span className="termIcon">
          <Search />
        </span>
        <div>
          <strong>{term.query}</strong>
          <small>
            {term.clicks} clicks · {term.events} conversions
          </small>
        </div>
        <b>{inr(term.cost_micros)}</b>
        <ChevronRight />
      </a>
    </div>
  );
}

const steps = [
  [
    FileUp,
    "Upload your reports",
    "Start with daily search terms from Google Ads. Add campaign totals to see how much of your spend the report covers.",
  ],
  [
    SlidersHorizontal,
    "Set your goal",
    "Choose a conversion event, currency and target cost per acquisition (CPA). Set how many days a click needs to convert.",
  ],
  [
    ListChecks,
    "Review and export",
    "Inspect the evidence for each flagged term. Dismiss it or approve an eligible exclusion, then download your choices as a CSV.",
  ],
] as const;
const features = [
  [
    ChartNoAxesCombined,
    "See where spend went",
    "View clicks, conversions, spend and daily trends. Separate recent clicks still waiting for conversions from mature results. See what share of campaign spend is visible.",
  ],
  [
    Search,
    "Find costly searches",
    "See terms with no conversions after spending 3× your target, or a CPA at least 1.5× target with three or more credited conversions. The largest spend appears first.",
  ],
  [
    ShieldCheck,
    "Protect valuable searches",
    "Mark phrases to protect, including your brand. “Free trial” is always protected. Flag irrelevant phrases like “jobs” yourself. AdYield matches whole words in sequence.",
  ],
  [
    ListChecks,
    "Check each decision",
    "Search the queue and filter open, approved or dismissed terms. Inspect dates, spellings, campaign and ad group IDs, clicks, cost, conversions and reasons. Reopen a decision anytime on the current audit.",
  ],
  [
    History,
    "Revisit earlier audits",
    "Open previous reports and saved decisions in audit history. The latest distinct upload is editable. Older reports are read-only. Repeating identical inputs reopens the saved audit.",
  ],
  [
    Download,
    "Export only what you approve",
    "Get a CSV with the campaign ID, ad group ID, original search term and exact match type. Check it against the latest results, then apply chosen exclusions manually in Google Ads.",
  ],
] as const;
function Template({ campaign = false }: { campaign?: boolean }) {
  const header = campaign
    ? "day,campaign_id,clicks,cost_micros,events"
    : "day,campaign_id,ad_group_id,query,clicks,cost_micros,events";
  return (
    <a
      download={campaign ? "campaigns.csv" : "terms.csv"}
      href={
        "data:text/csv;charset=utf-8," + encodeURIComponent(header + "\r\n")
      }
    >
      <Download />
      {campaign ? "Campaign totals" : "Search terms"} template
    </a>
  );
}
function Guide() {
  return (
    <div className="guide wrap" id="guide">
      <div>
        <span className="kicker">Before you start</span>
        <h2>
          What to bring.
          <br />
          What to expect.
        </h2>
        <p>
          Try the sample without uploading anything. When you’re ready, use
          these headers to prepare your own files.
        </p>
        <Template />
        <Template campaign />
      </div>
      <div>
        {[
          [
            "Which files can I use?",
            <>
              Use one account, currency, network and conversion goal per audit.
              Match the dates and filters across files. Rename columns to match
              the templates. Use one row per day, campaign, ad group and search
              term. For optional campaign totals, use one row per day and
              campaign.
              <br />
              <br />
              Use YYYY-MM-DD dates, whole clicks and cost in micros (₹1 =
              1,000,000 micros). Enter credited conversions in events. Fractions
              are allowed. Leave unknown values blank. Optional impressions must
              cover clicks. Use comma or tab separators and UTF-8 or UTF-16 with
              a byte order mark. The limits are 10 MiB per file and 100,000 rows
              combined.
            </>,
          ],
          [
            "What if my data is incomplete?",
            "AdYield checks for duplicate rows, invalid dates and counts, missing credit and mismatched totals. Missing campaign totals leave coverage unknown. If visible cost or clicks exceed matching campaign totals, findings are paused. You must verify tracking to enable findings. Terms with missing mature credit are skipped.",
          ],
          [
            "When can I approve an exclusion?",
            "A term needs a phrase you marked unrelated, at least one target CPA in mature spend, zero mature conversions and no positive or missing recent credit. Protected phrases, ambiguous spellings and unsafe spreadsheet cells cannot be exported. High spend alone only prompts inspection.",
          ],
          [
            "How should I interpret the numbers?",
            "Mature clicks are at least as old as the conversion lag you set on the audit date. Spend under review counts each flagged term once, even if several rules apply. It does not predict savings. If you verify one yes-or-no outcome per click, eligible findings can show the chance of zero conversions at your target CPA, assuming independent clicks and stable costs. This does not prove a term is irrelevant.",
          ],
          [
            "Does AdYield connect to my ad account?",
            "No. This version uses uploaded reports and explicit rules. It cannot sync Google Ads, monitor campaigns automatically, change bids, reallocate budgets, track payments or apply exclusions. It does not use AI to guess buyer intent. Run a new audit when you have fresh results.",
          ],
          [
            "Where is my information saved?",
            "This is a single-user workspace running on your computer. Uploaded file copies are temporary. Reports, flagged searches, filenames, settings and decisions stay in an unencrypted local database. There is no sign-in, cloud backup or team access control. Keep the server private and use one account per workspace.",
          ],
        ].map(([q, a]) => (
          <details key={String(q)}>
            <summary>
              {q}
              <Plus />
            </summary>
            <p>{a}</p>
          </details>
        ))}
      </div>
    </div>
  );
}
export function Landing() {
  const [menu, toggle] = useState(false);
  return (
    <div className="landing">
      <header>
        <nav className="wrap">
          <Logo />
          <div
            id="links"
            className={menu ? "expanded" : ""}
            onClick={() => toggle(false)}
          >
            <a href="#steps">How it works</a>
            <a href="#features">Features</a>
            <a href="#guide">FAQ</a>
          </div>
          <a className="dashLink" href="/?view=dashboard">
            Open dashboard <ArrowUpRight />
          </a>
          <button
            aria-label="Navigation"
            aria-expanded={menu}
            aria-controls="links"
            onClick={() => toggle(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>
        </nav>
      </header>
      <main>
        <div className="hero">
          <div className="wrap split">
            <div className="pitch">
              <span className="kicker">
                <i /> Google Ads search term audits
              </span>
              <h1>
                See where your <span>ad spend</span> goes.
              </h1>
              <p>
                Find costly searches in your Google Ads reports, see why they’re
                flagged, and choose which terms to exclude.
              </p>
              <Actions />
              <small>
                <LockKeyhole />
                Runs locally <i /> No Google Ads login required
              </small>
            </div>
            <Preview />
          </div>
        </div>
        <div className="wrap steps" id="steps">
          <span className="kicker">How it works</span>
          <h2>From CSV to a clear review queue.</h2>
          <div className="three">
            {steps.map(([Icon, title, copy], i) => (
              <article key={title}>
                <div>
                  <Icon />
                  <small>0{i + 1}</small>
                </div>
                <h3>{title}</h3>
                <p>{copy}</p>
              </article>
            ))}
          </div>
        </div>
        <div className="features" id="features">
          <div className="wrap">
            <span className="kicker">Features</span>
            <h2>What you can do in AdYield</h2>
            <div className="three">
              {features.map(([Icon, title, copy]) => (
                <article key={title}>
                  <Icon />
                  <h3>{title}</h3>
                  <p>{copy}</p>
                </article>
              ))}
            </div>
          </div>
        </div>
        <Guide />
        <div className="end">
          <div className="wrap">
            <div>
              <h2>See an audit in action.</h2>
              <p>Explore the sample or start with your own search terms.</p>
            </div>
            <Actions />
          </div>
        </div>
      </main>
      <footer className="wrap">
        <Logo />
        <a href="#steps">How it works</a>
        <a href="#features">Features</a>
        <a href="#guide">FAQ</a>
      </footer>
    </div>
  );
}
