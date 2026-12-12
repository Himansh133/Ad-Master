import React, { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowRight,
  ArrowUpFromLine,
  CalendarDays,
  Check,
  ChevronRight,
  CircleAlert,
  Download,
  FileText,
  History,
  LayoutDashboard,
  MousePointer2,
  Plus,
  Search,
  Target,
  Wallet,
  X,
} from "lucide-react";
import "@fontsource-variable/inter";
import "./style.css";
import { Landing, Logo } from "./landing";

type Finding = {
  campaign: string;
  ad_group: string;
  spellings: string[];
  reasons: string[];
  query: string;
  clicks: number;
  events: string;
  cost_micros: string;
  days: string[];
  approval_id?: string;
  p_zero_at_target: number | null;
};
type Report = {
  id: string;
  name: string;
  readonly: boolean;
  as_of: string;
  cutoff: string;
  warnings: string[];
  daily: { day: string; other: string; review: string }[];
  goal: {
    event: string;
    currency: string;
    target_micros: string;
    lag_days: number;
  };
  findings: Finding[];
  decisions: Record<number, string>;
  known_mature_events: string;
  visible_mature_micros: string;
  visible_pending_micros: string;
  campaign_mature_micros: string | null;
  coverage: string | null;
  under_review_micros: string;
  mature_clicks: number;
};
type Entry = { id: string; name: string; created: string };
const dates = (day: string) =>
  new Date(day + "T12:00:00").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
  });
const labels: Record<string, string> = {
  business_intent_mismatch: "Irrelevant intent",
  zero_events_at_3x_target: "No conversions at 3× target",
  high_cpa: "High CPA",
  zero_unlikely_at_target: "Zero conversions unlikely at target",
  target_unreachable_at_observed_cpc: "Target unreachable at this click cost",
  coverage_unknown: "Add campaign totals to measure coverage.",
  coverage_incomplete: "Campaign totals are incomplete.",
  coverage_scope_mismatch:
    "Term data exceeds campaign totals. Check your filters before reviewing.",
  coverage_zero_campaign_spend: "No mature campaign spend.",
  tracking_or_goal_unverified: "Tracking is unverified. Findings are off.",
  missing_mature_credit:
    "Some conversion counts are missing. Affected terms are excluded.",
  review_tracking_all_zero_or_missing:
    "No conversions recorded. Check your tracking.",
};
async function request(path: string, init?: RequestInit) {
  const res = await fetch("/api/audits" + path, init);
  if (!res.ok) {
    const d = await res.json().catch(() => ({}));
    throw new Error(
      typeof d.detail === "string"
        ? d.detail
        : "Unable to complete the request. Check your inputs.",
    );
  }
  return res;
}
function Modal({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog ref={ref} onCancel={close} aria-label={title}>
      <div className="row">
        <h2>{title}</h2>
        <button aria-label="Close" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
function Upload({
  submit,
  busy,
}: {
  submit: (data: FormData) => void;
  busy: boolean;
}) {
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        const data = new FormData(e.currentTarget);
        if (!(data.get("campaigns") as File).size) data.delete("campaigns");
        submit(data);
      }}
    >
      <p>
        Upload daily reports for one account with matching dates and filters. Up
        to 10 MiB per file.
      </p>
      <label>
        Search terms CSV
        <input required name="terms" type="file" accept=".csv,.tsv" />
      </label>
      <label>
        Campaign totals CSV (optional)
        <input name="campaigns" type="file" accept=".csv,.tsv" />
      </label>
      <details>
        <summary>Required columns</summary>
        <p>
          day, campaign_id, ad_group_id, query, clicks, cost_micros, events.
          Omit ad_group_id and query for campaign totals. Use YYYY-MM-DD dates.
          One currency unit equals 1,000,000 micros.
        </p>
      </details>
      <div className="pair">
        <label>
          Conversion event
          <input required name="event" defaultValue="Trial signup" />
        </label>
        <label>
          Currency code
          <input
            required
            name="currency"
            pattern="[a-zA-Z]{3}"
            defaultValue="INR"
          />
        </label>
        <label>
          Target CPA
          <input
            required
            name="target"
            type="number"
            min="0.000001"
            step="0.000001"
            placeholder="200"
          />
        </label>
        <label>
          Conversion lag (days)
          <input required name="lag" type="number" min="0" defaultValue="14" />
        </label>
        <label>
          Audit date
          <input
            required
            name="as_of"
            type="date"
            defaultValue={new Date().toLocaleDateString("sv-SE")}
          />
        </label>
        <label>
          Unrelated phrases
          <input name="unrelated" placeholder="jobs, careers" />
        </label>
      </div>
      <label>
        Protected phrases (free trial is always protected)
        <input name="protected" placeholder="brand name, product name" />
      </label>
      <label className="check">
        <input type="checkbox" name="verified" />I verified conversion tracking.
        Enable findings.
      </label>
      <label className="check">
        <input type="checkbox" name="binary" />I verified one binary outcome per
        click. Enable probability checks.
      </label>
      <button className="primary" disabled={busy}>
        <ArrowUpFromLine /> {busy ? "Running…" : "Run audit"}
      </button>
    </form>
  );
}

function Chart({
  r,
  money,
}: {
  r: Report;
  money: (v: string | number) => string;
}) {
  const days = r.daily;
  const step = Math.max(1, Math.ceil(days.length / 28));
  const groups = days
    .filter((_, i) => i % step === 0)
    .map((d, i) => {
      const rows = days.slice(i * step, (i + 1) * step);
      return {
        day: d.day,
        end: rows.at(-1)!.day,
        review: rows.reduce((n, x) => n + Number(x.review), 0),
        other: rows.reduce((n, x) => n + Number(x.other), 0),
      };
    });
  const max = Math.max(1, ...groups.map((d) => d.review + d.other));
  const unit = 10 ** Math.floor(Math.log10(max / 4));
  const ceiling = Math.ceil(max / (4 * unit)) * 4 * unit;
  return (
    <section className="chart">
      <div className="row">
        <h2>Mature spend</h2>
        <div className="legend">
          <span>Other spend</span>
          <span>Under review</span>
        </div>
      </div>
      {!groups.length ? (
        <p>No mature days in this report.</p>
      ) : (
        <div className="plot">
          {[4, 3, 2, 1, 0].map((k) => (
            <div className="line" key={k}>
              <span>{money((ceiling * k) / 4)}</span>
            </div>
          ))}
          <div className="bars">
            {groups.map((d, i) => {
              const caption =
                dates(d.day) + (d.end !== d.day ? " – " + dates(d.end) : "");
              const tip =
                caption +
                " · " +
                money(d.other + d.review) +
                " total · " +
                money(d.review) +
                " under review";
              return (
                <div className="bar" key={d.day} tabIndex={0} aria-label={tip}>
                  <div className="tip">{tip}</div>
                  <i style={{ height: (100 * d.review) / ceiling + "%" }} />
                  <b style={{ height: (100 * d.other) / ceiling + "%" }} />
                  {i % Math.ceil(groups.length / 7) === 0 && (
                    <small>{dates(d.day)}</small>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
const view = new URLSearchParams(location.search).get("view");
function App() {
  const [r, set] = useState<Report>(),
    [history, list] = useState<Entry[]>([]);
  const [modal, show] = useState<"upload" | "history" | number | null>(null);
  const [err, error] = useState(""),
    [busy, wait] = useState(false),
    [tab, filter] = useState("All"),
    [q, search] = useState("");
  async function task(fn: () => Promise<void>) {
    error("");
    wait(true);
    try {
      await fn();
    } catch (e) {
      error((e as Error).message);
    } finally {
      wait(false);
    }
  }
  function open(report: Report) {
    set(report);
    show(null);
    filter("All");
    search("");
    window.scrollTo(0, 0);
  }
  async function refresh() {
    const h: Entry[] = await (await request("")).json();
    list(h);
    return h;
  }
  useEffect(() => {
    task(async () => {
      const h = await refresh();
      const sample = view === "sample" || view === "example";
      const report: Report = await (
        await request("/" + (sample ? "demo" : h[0]?.id || "demo"))
      ).json();
      open(report);
      if (view === "new") show("upload");
      if (view === "example") {
        const index = report.findings.findIndex(
          (f) => f.query === "invoice software jobs",
        );
        if (index >= 0) show(index);
      }
      if (view === "new" || view === "example")
        window.history.replaceState(
          null,
          "",
          sample ? "/?view=sample" : "/?view=dashboard",
        );
    });
  }, []);
  if (!r) return <main role="status">{err || "Loading audit…"}</main>;
  const id = "/" + r.id;
  const money = (v: string | number) => {
    const n = Number(v) / 1e6;
    try {
      return new Intl.NumberFormat(
        r.goal.currency === "INR" ? "en-IN" : "en-US",
        {
          style: "currency",
          currency: r.goal.currency,
          minimumFractionDigits: 0,
          maximumFractionDigits: Math.abs(n) < 1 ? 6 : 2,
        },
      ).format(n);
    } catch {
      return r.goal.currency + " " + n;
    }
  };
  const f = typeof modal === "number" ? r.findings[modal] : null;
  const status = (i: number) =>
    ({ dismissed: "Dismissed", accepted: "Approved" })[r.decisions[i]] ||
    "Open";
  const approved = r.findings.filter((_, i) => status(i) === "Approved").length;
  const stats = [
    [
      Wallet,
      "Mature spend",
      money(r.visible_mature_micros),
      money(r.visible_pending_micros) + " pending",
    ],
    [
      CircleAlert,
      "Under review",
      money(r.under_review_micros),
      r.findings.length +
        (r.findings.length === 1 ? " flagged term" : " flagged terms"),
    ],
    [
      MousePointer2,
      "Mature clicks",
      r.mature_clicks.toLocaleString(),
      "Across visible terms",
    ],
    [Target, "Conversions", r.known_mature_events, r.goal.event],
  ] as const;
  const visible = r.findings
    .map((item, i) => ({ item, i }))
    .filter(
      ({ item, i }) =>
        (tab === "All" || status(i) === tab) &&
        item.query.includes(q.trim().toLowerCase()),
    );
  function decide(decision: string) {
    task(async () => {
      const decisions = await (
        await request(id + "/" + modal, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ decision }),
        })
      ).json();
      set({ ...r!, decisions });
      show(null);
      filter("All");
    });
  }
  const percent =
    r.coverage === null ? null : Math.round(Number(r.coverage) * 1000) / 10;
  const exportFile = () =>
    task(async () => {
      const url = URL.createObjectURL(
        await (await request(id + "/export")).blob(),
      );
      const a = document.createElement("a");
      a.href = url;
      a.download = (r.id === "demo" ? "sample-" : "") + "exclusions.csv";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
    });
  const alert = err && <p role="alert">{err}</p>;
  return (
    <>
      <header>
        <nav>
          <Logo />
          <button className="active" onClick={() => window.scrollTo(0, 0)}>
            <LayoutDashboard />
            Overview
          </button>
          <button
            disabled={busy}
            onClick={() =>
              task(async () => {
                await refresh();
                show("history");
              })
            }
          >
            <History />
            Audit history
          </button>
          <button
            className="primary"
            onClick={() => {
              error("");
              show("upload");
            }}
          >
            <Plus />
            New audit
          </button>
        </nav>
      </header>
      <main className="workspace">
        <div className="row intro">
          <div>
            <div className="title">
              <h1>Search term audit</h1>
              {r.id === "demo" ? (
                <span className="badge">Sample data</span>
              ) : (
                <span>{r.name}</span>
              )}
            </div>
            <p>
              Target CPA <strong>{money(r.goal.target_micros)}</strong>{" "}
              <em>·</em> {r.goal.event} <em>·</em> {r.goal.lag_days}-day
              conversion lag
            </p>
          </div>
          <span className="date">
            <CalendarDays />
            As of {dates(r.as_of)} {r.as_of.slice(0, 4)}
          </span>
        </div>
        {modal === null && alert}
        {r.readonly && (
          <p className="notice">
            This is a previous audit. Review and export are available on the
            latest upload.
          </p>
        )}
        {r.warnings.length > 0 && (
          <p className="notice">
            {r.warnings.map((w) => labels[w] || w).join(" ")}
          </p>
        )}
        <div className="stats">
          {stats.map(([Icon, label, value, caption]) => (
            <section key={label}>
              <div>
                <Icon />
                {label}
              </div>
              <strong>{value}</strong>
              <small>{caption}</small>
            </section>
          ))}
        </div>
        <div className="graphs">
          <Chart r={r} money={money} />
          <section className="coverage">
            <h2>Spend coverage</h2>
            <div
              className="ring"
              style={{
                background:
                  "conic-gradient(#365fea " + (percent || 0) + "%, #e8edfa 0)",
              }}
            >
              <div>
                <strong>{percent === null ? "—" : percent + "%"}</strong>
                <small>Visible</small>
              </div>
            </div>
            <div className="row">
              <span>Visible spend</span>
              <b>{money(r.visible_mature_micros)}</b>
            </div>
            <div className="row">
              <span>Campaign spend</span>
              <b>
                {r.campaign_mature_micros === null
                  ? "Unknown"
                  : money(r.campaign_mature_micros)}
              </b>
            </div>
          </section>
        </div>
        <section className="queue">
          <div className="row">
            <div>
              <h2>
                Review queue <span>{r.findings.length}</span>
              </h2>
              <p className="queueHelp">
                {r.readonly
                  ? "Open a term to view its evidence."
                  : "Open a term to inspect the evidence and review your options."}
              </p>
            </div>
            <button
              disabled={!approved || r.readonly || busy}
              className="outline"
              onClick={exportFile}
            >
              <Download />
              Export approved ({approved})
            </button>
          </div>
          <div className="row filters">
            <div>
              {["All", "Open", "Approved", "Dismissed"].map((t) => (
                <button
                  key={t}
                  aria-pressed={tab === t}
                  onClick={() => filter(t)}
                >
                  {t}
                </button>
              ))}
            </div>
            <label className="search">
              <Search />
              <input
                type="search"
                placeholder="Search terms"
                aria-label="Search terms"
                value={q}
                onChange={(e) => search(e.target.value)}
              />
            </label>
          </div>
          <div className="grid headings">
            <span>Search term</span>
            <span>Reason</span>
            <span>Spend</span>
            <span>Clicks</span>
            <span>Conversions</span>
            <span>Status</span>
          </div>
          {visible.map(({ item, i }) => (
            <button
              className="grid"
              key={i}
              onClick={() => {
                error("");
                show(i);
              }}
            >
              <b>{item.spellings[0]}</b>
              <span>
                {labels[item.reasons[0]]}
                {item.approval_id && (
                  <small className="eligible">Eligible for exclusion</small>
                )}
              </span>
              <b>{money(item.cost_micros)}</b>
              <span>{item.clicks}</span>
              <span>{item.events}</span>
              <span className={"status " + status(i)}>{status(i)}</span>
              <ChevronRight />
            </button>
          ))}
          {!visible.length && (
            <p className="empty">
              {r.findings.length
                ? "No terms match your filters."
                : "No findings for these settings."}
            </p>
          )}
        </section>
        <footer>
          Mature through {dates(r.cutoff)} {r.cutoff.slice(0, 4)}. Savings
          require follow-up measurement.
        </footer>
      </main>
      {modal !== null && (
        <Modal
          title={
            modal === "upload"
              ? "New audit"
              : modal === "history"
                ? "Audit history"
                : "Review search term"
          }
          close={() => {
            if (!busy) {
              show(null);
              error("");
            }
          }}
        >
          {alert}
          {modal === "upload" && (
            <Upload
              busy={busy}
              submit={(data) =>
                task(async () =>
                  open(
                    await (
                      await request("", { method: "POST", body: data })
                    ).json(),
                  ),
                )
              }
            />
          )}
          {modal === "history" &&
            [
              ...history,
              { id: "demo", name: "Sample audit", created: "Synthetic data" },
            ].map((h) => (
              <button
                key={h.id}
                className="entry"
                disabled={busy}
                onClick={() =>
                  task(async () =>
                    open(await (await request("/" + h.id)).json()),
                  )
                }
              >
                <FileText />
                <span>
                  {h.name}
                  <small>
                    {h.created}
                    {h.id !== "demo" && " UTC"}
                  </small>
                </span>
                {r.id === h.id ? <Check /> : <ArrowRight />}
              </button>
            ))}
          {f && typeof modal === "number" && (
            <>
              <h3>{f.spellings.join(" / ")}</h3>
              <p>
                Campaign {f.campaign} · Ad group {f.ad_group}
              </p>
              <p>
                {money(f.cost_micros)} spent on {f.clicks} clicks · {f.events}{" "}
                conversions
              </p>
              <p>
                {f.days.length === 1
                  ? "Mature activity on " + f.days[0]
                  : f.days.length +
                    " mature days from " +
                    f.days[0] +
                    " through " +
                    f.days.at(-1)}
              </p>
              <ul>
                {f.reasons.map((s) => (
                  <li key={s}>{labels[s]}</li>
                ))}
              </ul>
              {f.p_zero_at_target !== null && (
                <p>
                  At your target CPA, the probability of zero conversions over
                  these clicks is {(f.p_zero_at_target * 100).toPrecision(3)}%.
                </p>
              )}
              <p className="notice">
                {f.approval_id
                  ? "Approve [" +
                    f.spellings[0] +
                    "] for manual exact-match exclusion in this ad group. Nothing changes in Google Ads."
                  : "Inspection only. This term is ineligible for exclusion."}
              </p>
              {!r.readonly && (
                <div className="actions">
                  {status(modal) === "Open" ? (
                    <>
                      <button
                        className="outline"
                        disabled={busy}
                        onClick={() => decide("dismissed")}
                      >
                        Dismiss
                      </button>
                      {f.approval_id && (
                        <button
                          className="primary"
                          disabled={busy}
                          onClick={() => decide("accepted")}
                        >
                          <Check />
                          Approve exclusion
                        </button>
                      )}
                    </>
                  ) : (
                    <button
                      className="outline"
                      disabled={busy}
                      onClick={() => decide("open")}
                    >
                      Reopen finding
                    </button>
                  )}
                </div>
              )}
            </>
          )}
        </Modal>
      )}
    </>
  );
}
const dashboard = ["dashboard", "new", "example", "sample"].includes(
  view || "",
);
if (dashboard) document.title = "AdYield · Search term audit";
createRoot(document.getElementById("root")!).render(
  dashboard ? <App /> : <Landing />,
);
