import { useEffect, useState, useMemo } from "react";
import { createRoot } from "react-dom/client";
import {
  Button,
  Confirm,
  Choices,
  Notice,
  Evidence,
  FlowTable,
} from "./system";
import {
  scenario,
  blank,
  batch,
  filters,
  queues,
  state,
  hours,
  families,
  type Flow,
  type Batch,
  type Filters,
  type Review,
} from "./scenario";
import { Wizard } from "./wizard";
import "./prototype.css";

const key = "vigil.preview.v1";
const pages = ["Overview", "Investigations", "Imports"];
const initial = {
  active: 1,
  batches: [batch(1, "Wednesday.csv", 240), batch(2, "Monday.csv", 96)],
};
function route() {
  return location.hash.slice(1).split("/");
}
function go(dest: string) {
  if (location.hash === "#" + dest) return;
  history.replaceState({ ...history.state, scroll: window.scrollY }, "");
  location.hash = dest;
  window.scrollTo(0, 0);
}
function App() {
  const [db, save] = useState<typeof initial>(
    () => JSON.parse(sessionStorage.getItem(key) ?? "null") ?? initial,
  );
  const [[page = "Overview", sub], navigate] = useState(route);
  const active = db.batches.find((b) => b.id === db.active);
  const flows = useMemo(() => (active ? scenario(active) : []), [active?.id]);
  useEffect(() => {
    sessionStorage.setItem(key, JSON.stringify(db));
  }, [db]);
  useEffect(() => {
    const change = () => {
      navigate(route());
      const y = history.state?.scroll ?? 0;
      requestAnimationFrame(() => window.scrollTo(0, y));
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  function update(b: Batch) {
    save({
      ...db,
      active: b.id,
      batches: db.batches.map((x) => (x.id === b.id ? b : x)),
    });
  }
  function investigate(
    b: Batch,
    q = queues[0],
    changes: Partial<Filters> = {},
  ) {
    update({
      ...b,
      queue: q,
      views: { ...b.views, [q]: { ...filters, ...changes } },
    });
    go("Investigations");
  }
  const title = pages.includes(page) ? page : "Overview";
  const good = db.batches.filter((b) => !b.error);
  return (
    <div className="vigil proto">
      <header className="bar">
        <div className="wrap row mast">
          <strong className="wordmark">VIGIL</strong>
          <nav>
            <Choices
              label="Navigation"
              items={pages}
              value={page === "Upload" ? "Imports" : title}
              onChange={go}
            />
          </nav>
          <Button tone="quiet" onClick={() => go("Upload")}>
            + Import CSV
          </Button>
        </div>
      </header>
      <main className="wrap">
        {page === "Upload" ? (
          <Wizard
            cancel={() => go("Imports")}
            finish={(info) => {
              const b = batch(Date.now(), info.name, info.count, info.error);
              save({
                active: b.error ? db.active : b.id,
                batches: [b, ...db.batches],
              });
              go(b.error ? "Imports/" + b.id : "Overview");
            }}
          />
        ) : (
          <>
            <div className="row spread">
              <h1>{title}</h1>
              {title !== "Imports" && active && (
                <select
                  aria-label="Active import"
                  value={active.id}
                  onChange={(e) => {
                    save({ ...db, active: Number(e.target.value) });
                    go(title);
                  }}
                >
                  {good.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name} · #{db.batches.length - db.batches.indexOf(b)}
                    </option>
                  ))}
                </select>
              )}
            </div>
            {title === "Imports" ? (
              <section className="section stack">
                <p className="secondary">
                  Import history · {db.batches.length} files
                </p>
                {!db.batches.length && (
                  <Notice>No imports yet. Choose Import CSV to start.</Notice>
                )}
                {db.batches.map((b) => (
                  <div key={b.id} className="bar stack history">
                    <div className="row spread">
                      <Button
                        tone="quiet"
                        aria-expanded={sub === String(b.id)}
                        onClick={() =>
                          go(
                            sub === String(b.id)
                              ? "Imports"
                              : "Imports/" + b.id,
                          )
                        }
                      >
                        {sub === String(b.id) ? "−" : "+"} {b.name}
                      </Button>
                      <small>{b.date}</small>
                      <code>{b.count} flows</code>
                      <span className={b.error ? "" : "accent"}>
                        {b.error ? "Failed" : "Completed"}
                      </span>
                    </div>
                    {sub === String(b.id) && (
                      <>
                        {b.error ? (
                          <Notice error>{b.error}</Notice>
                        ) : (
                          <>
                            <p>
                              ML 1.0.0 simulation · Independent review ·{" "}
                              {b.count} synthetic records
                            </p>
                            <div className="row">
                              <Button
                                onClick={() => {
                                  update(b);
                                  go("Overview");
                                }}
                              >
                                Open overview
                              </Button>
                              <Button onClick={() => investigate(b)}>
                                Investigate
                              </Button>
                            </div>
                          </>
                        )}
                        <div>
                          <Button
                            tone="quiet"
                            onClick={() => {
                              if (
                                !window.confirm(
                                  "Delete " +
                                    b.name +
                                    " and its preview notes?",
                                )
                              )
                                return;
                              const batches = db.batches.filter(
                                (r) => r.id !== b.id,
                              );
                              save({
                                batches,
                                active:
                                  b.id === db.active
                                    ? (batches.find((r) => !r.error)?.id ?? 0)
                                    : db.active,
                              });
                              go("Imports");
                            }}
                          >
                            Delete preview import
                          </Button>
                        </div>
                      </>
                    )}
                  </div>
                ))}
              </section>
            ) : !active ? (
              <section className="section stack">
                <h2>No flows imported</h2>
                <div>
                  <Button tone="primary" onClick={() => go("Upload")}>
                    Import CSV
                  </Button>
                </div>
              </section>
            ) : title === "Investigations" ? (
              <Workspace
                key={active.id}
                b={active}
                flows={flows}
                update={update}
                detail={sub === "detail"}
              />
            ) : (
              <Overview
                b={active}
                flows={flows}
                open={(q, c) => investigate(active, q, c)}
              />
            )}
          </>
        )}
        <footer className="row spread secondary">
          <span>Interactive prototype · Synthetic data only</span>
          <span>Independent review · Tab session</span>
        </footer>
      </main>
    </div>
  );
}

function Overview({
  b,
  flows,
  open,
}: {
  b: Batch;
  flows: Flow[];
  open: (q: string, c?: Partial<Filters>) => void;
}) {
  const count = (label: string) =>
    flows.filter((f) => f.decision === label).length;
  const pending = flows.filter((f) => state(b, f) === "Open").length;
  const closed = flows.filter((f) => state(b, f) === "Closed").length;
  const totals = [
    flows.length,
    count("Attack alert"),
    count("Anomaly review"),
    count("Unflagged"),
  ];
  const buckets = hours.map((h) => flows.filter((f) => f.hour === h));
  const series = ["Attack alert", "Anomaly review"].map((k) =>
    buckets.map((arr) => arr.filter((f) => f.decision === k).length),
  );
  const max = Math.max(...series.flat(), 1);
  const ranked = families
    .map((name) => ({ name, n: flows.filter((f) => f.family === name).length }))
    .sort((a, b) => b.n - a.n);
  return (
    <>
      <div className="metrics section">
        {["Total flows", ...queues.slice(0, 2), "Unflagged"].map((name, i) => (
          <button
            key={name}
            onClick={() =>
              open(
                [queues[2], queues[0], queues[1], queues[2]][i],
                i === 3 ? { decision: name } : {},
              )
            }
          >
            <span>{name}</span>
            <strong>{totals[i]}</strong>
          </button>
        ))}
      </div>
      <section className="section stack">
        <div className="row spread">
          <h2>Detection activity</h2>
          <small>Hourly · Synthetic clock</small>
        </div>
        <div className="row">
          <span className="accent">━ Attack alerts</span>
          <span className="secondary">┄ Anomaly review</span>
        </div>
        <div className="plot">
          <div className="scale">
            <small>{max}</small>
            <small>0</small>
          </div>
          <svg
            viewBox="0 0 1000 160"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            {[0, 1, 2, 3].map((i) => (
              <line
                key={i}
                x1="0"
                x2="1000"
                y1={5 + i * 50}
                y2={5 + i * 50}
                stroke="var(--rule)"
              />
            ))}
            {series.map((arr, i) => (
              <polyline
                key={i}
                points={arr
                  .map((n, x) => 50 + x * 100 + "," + (155 - (150 * n) / max))
                  .join(" ")}
                stroke={i ? "var(--subtle)" : "var(--mint)"}
                strokeWidth="2"
                strokeDasharray={i ? "6 5" : ""}
                fill="none"
                vectorEffect="non-scaling-stroke"
              />
            ))}
          </svg>
          <div className="ticks">
            {hours.map((h, i) => (
              <button
                key={h}
                title={
                  h +
                  " · " +
                  series[0][i] +
                  " alerts · " +
                  series[1][i] +
                  " reviews"
                }
                aria-label={
                  "Inspect " +
                  h +
                  ", " +
                  series[0][i] +
                  " alerts and " +
                  series[1][i] +
                  " reviews"
                }
                onClick={() => open(queues[2], { hour: h })}
              >
                {h.slice(0, 2)}
              </button>
            ))}
          </div>
        </div>
      </section>
      <div className="split bar">
        <section className="stack">
          <h2>Predicted attack families</h2>
          <div>
            {ranked
              .filter((f) => f.n)
              .map(({ name, n }) => (
                <button
                  key={name}
                  className="family"
                  onClick={() => open(queues[0], { family: name })}
                >
                  <span>{name}</span>
                  <i style={{ width: (n / ranked[0].n) * 100 + "%" }} />
                  <code>{n}</code>
                </button>
              ))}
            {!totals[1] && <Notice>No predicted attacks</Notice>}
          </div>
        </section>
        <section className="stack">
          <h2>Investigation progress</h2>
          <dl>
            <dt>Open</dt>
            <dd>{pending}</dd>
            <dt>Closed</dt>
            <dd>{closed}</dd>
          </dl>
          <progress
            value={closed}
            max={pending + closed || 1}
            aria-label="Closed cases"
          />
          <div className="row">
            <Button
              tone="primary"
              disabled={!pending}
              onClick={() => open(queues[2], { status: "Open" })}
            >
              Continue investigation →
            </Button>
            <Button
              tone="quiet"
              onClick={() => open(queues[2], { status: "Closed" })}
            >
              View closed
            </Button>
          </div>
        </section>
      </div>
    </>
  );
}

function Workspace({
  b,
  flows,
  update,
  detail,
}: {
  b: Batch;
  flows: Flow[];
  update: (b: Batch) => void;
  detail: boolean;
}) {
  const q = b.queue;
  const all = q === queues[2];
  const v = b.views[q] ?? filters;
  function change(patch: Partial<Filters>, reviews = b.reviews) {
    update({
      ...b,
      reviews,
      views: { ...b.views, [q]: { ...v, page: 0, ...patch } },
    });
  }
  function matching(v: Filters, b: Batch) {
    const rows = flows
      .filter(
        (f) =>
          all ||
          (q === queues[0] ? !!f.family : f.decision === "Anomaly review"),
      )
      .filter(
        (f) =>
          (v.status === "All" || state(b, f) === v.status) &&
          (!v.family || f.family === v.family) &&
          (!v.proto || f.protocol === v.proto) &&
          (!v.hour || f.hour === v.hour) &&
          (!v.decision || f.decision === v.decision),
      )
      .filter((f) =>
        [f.id, f.src, f.dst, f.port, f.sport].some((field) =>
          String(field).includes(v.q.trim().replace(/^#/, "")),
        ),
      )
      .map((f) => ({
        ...f,
        summary: all ? f.decision : f.family || f.s.toFixed(4),
      }));
    if (v.sort === "Oldest") rows.reverse();
    if (v.sort === "PCA error") rows.sort((a, b) => b.s - a.s);
    if (v.sort === "Probability") rows.sort((a, b) => b.p - a.p);
    return rows;
  }
  const rows = matching(v, b);
  const page = Math.min(v.page, Math.max(0, Math.ceil(rows.length / 10) - 1));
  const visible = rows.slice(page * 10, page * 10 + 10);
  const item = visible.find((f) => f.id === v.id) ?? visible[0];
  const active = !!(
    v.family ||
    v.hour ||
    v.proto ||
    v.decision ||
    v.sort !== "Newest"
  );
  function choose(id: number) {
    change({ id, page });
    if (matchMedia("(max-width:68rem)").matches && !detail) {
      go("Investigations/detail");
      history.replaceState({ fromList: true }, "");
    }
  }
  const options = (
    field: "family" | "proto" | "hour" | "decision" | "sort" | "status",
    label: string,
    values: string[],
  ) => (
    <select
      aria-label={label}
      value={v[field]}
      onChange={(e) => change({ [field]: e.target.value })}
    >
      {field !== "sort" && field !== "status" && (
        <option value="">{label}</option>
      )}
      {values.map((k) => (
        <option key={k} value={k}>
          {k === "All" ? "All statuses" : k}
        </option>
      ))}
    </select>
  );
  useEffect(() => {
    function press(e: KeyboardEvent) {
      if (
        e.ctrlKey ||
        e.metaKey ||
        e.altKey ||
        document.querySelector("dialog[open]") ||
        (e.target as Element)?.closest("input,textarea,select")
      )
        return;
      if (e.key === "/" && !detail) {
        e.preventDefault();
        document.querySelector<HTMLInputElement>(".search")?.focus();
      }
      if (!item || !["j", "k", "ArrowUp", "ArrowDown"].includes(e.key)) return;
      e.preventDefault();
      const next =
        rows[
          rows.indexOf(item) + (["j", "ArrowDown"].includes(e.key) ? 1 : -1)
        ];
      if (next)
        change({ id: next.id, page: Math.floor(rows.indexOf(next) / 10) });
    }
    window.addEventListener("keydown", press);
    return () => window.removeEventListener("keydown", press);
  });
  return (
    <div className={detail && item ? "show-detail" : "show-list"}>
      <div className="row spread section tabs">
        <Choices
          label="Queue"
          items={queues}
          value={q}
          onChange={(queue) => {
            update({ ...b, queue });
            go("Investigations");
          }}
        />
        <small>{rows.length} matching flows</small>
      </div>
      <div className="split">
        <section className="stack" aria-label="Flow list">
          <div className="row">
            <input
              className="search"
              type="search"
              aria-label="Search"
              placeholder="Search flow, IP or port"
              value={v.q}
              onChange={(e) => change({ q: e.target.value })}
            />
            {options(
              "status",
              "Status",
              all
                ? ["All", "Open", "Closed", "Unreviewed"]
                : ["All", "Open", "Closed"],
            )}
          </div>
          <details key={q} open={active || undefined}>
            <summary>Filters & sort{active ? " · Active" : ""}</summary>
            <div className="row">
              {q !== queues[1] && options("family", "Family", families)}
              {all &&
                options("decision", "Decision", [
                  "Attack alert",
                  "Anomaly review",
                  "Unflagged",
                ])}
              {options("proto", "Protocol", ["TCP", "UDP"])}
              {options("hour", "Hour", hours)}
              {options("sort", "Sort", [
                "Newest",
                "Oldest",
                "Probability",
                "PCA error",
              ])}
              <Button onClick={() => change(filters)}>Reset</Button>
            </div>
          </details>
          {item ? (
            <>
              <FlowTable
                rows={visible}
                selected={item.id}
                onPick={choose}
                heading={
                  all
                    ? "Decision"
                    : q === queues[0]
                      ? "Prediction"
                      : "PCA error"
                }
              />
              <div className="row spread">
                <small>
                  {page * 10 + 1}–{page * 10 + visible.length} of {rows.length}
                </small>
                <div className="row">
                  <Button
                    disabled={!page}
                    onClick={() => change({ page: page - 1, id: 0 })}
                  >
                    Previous
                  </Button>
                  <Button
                    disabled={(page + 1) * 10 >= rows.length}
                    onClick={() => change({ page: page + 1, id: 0 })}
                  >
                    Next
                  </Button>
                </div>
              </div>
            </>
          ) : (
            <div role="status">
              No matching flows.{" "}
              <Button onClick={() => change(filters)}>Clear filters</Button>
            </div>
          )}
        </section>
        <section className="stack" aria-label="Flow detail">
          <Button
            className="back"
            onClick={() =>
              history.state?.fromList ? history.back() : go("Investigations")
            }
          >
            ← Back to flows
          </Button>
          {item ? (
            <ReviewPanel
              key={item.id}
              b={b}
              f={item}
              write={(review) => {
                const reviews = { ...b.reviews, [item.id]: review };
                const moves =
                  v.status !== "All" &&
                  state({ ...b, reviews }, item) !== v.status;
                if (moves && !review.closed)
                  change(
                    {
                      status: "Open",
                      id: item.id,
                      page: Math.floor(
                        matching(
                          { ...v, status: "Open" },
                          { ...b, reviews },
                        ).findIndex((f) => f.id === item.id) / 10,
                      ),
                    },
                    reviews,
                  );
                else change({ page, id: item.id }, reviews);
                if (moves && review.closed && detail) go("Investigations");
              }}
            />
          ) : (
            <small>No flow selected</small>
          )}
        </section>
      </div>
    </div>
  );
}

function ReviewPanel({
  b,
  f,
  write,
}: {
  b: Batch;
  f: Flow;
  write: (r: Review) => void;
}) {
  const d = b.reviews[f.id] ?? blank;
  const [help, request] = useState(false);
  return (
    <>
      <div className="row spread">
        <h2>
          Flow <span className="accent">#{f.id}</span>
        </h2>
        <small>
          {state(b, f)} {d.closed && "· " + d.verdict}
        </small>
      </div>
      <code className="secondary">
        {f.src}:{f.sport} → {f.dst}:{f.port} · {f.protocol} · {f.time}
      </code>
      <p>
        {f.decision}
        {f.family
          ? " · Predicted " +
            f.family +
            (f.flagged
              ? " · Both detectors flagged this flow."
              : " · Fusion accepted the binary alert.")
          : f.flagged
            ? " · Only PCA flagged this flow."
            : " · Neither detector flagged this flow."}
      </p>
      <Evidence
        rows={[
          ["Attack probability", f.p.toFixed(4), "≥ 0.0180"],
          ["PCA error", f.s.toFixed(4), "> 0.0700"],
        ]}
      />
      <details>
        <summary>Model details</summary>
        <p>ML 1.0.0 · Simulated scores</p>
        <dl>
          <dt>Binary cutoff</dt>
          <dd>0.0179929678</dd>
          <dt>PCA cutoff</dt>
          <dd>0.0699615627527237</dd>
          {f.family && (
            <>
              <dt>Family confidence</dt>
              <dd>0.9997</dd>
            </>
          )}
        </dl>
        <p>
          Combined fusion ·{" "}
          {f.family
            ? f.flagged
              ? "BOTH_POSITIVE"
              : "FUSION_ACCEPTED"
            : f.flagged
              ? "PCA_ONLY"
              : "NEITHER"}
        </p>
      </details>
      <details>
        <summary>Feature evidence</summary>
        <table className="evidence">
          <thead>
            <tr>
              <th>Feature</th>
              <th>Observed</th>
              <th>Median</th>
              <th>P95</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Packets</td>
              <td>{f.packets}</td>
              <td>24</td>
              <td>218</td>
            </tr>
            <tr>
              <td>Duration (s)</td>
              <td>{f.duration}</td>
              <td>1.3</td>
              <td>7.2</td>
            </tr>
          </tbody>
        </table>
        <small>
          Illustrative reference · Largest PCA deviation:{" "}
          {f.packets > 218 ? "packet count" : "duration"}
        </small>
      </details>
      {state(b, f) === "Unreviewed" ? (
        <Button onClick={() => write({ ...blank, saved: true })}>
          Start investigation
        </Button>
      ) : (
        <>
          <label>
            <strong>Investigation notes</strong>
            <textarea
              rows={3}
              placeholder="What supports your decision?"
              value={d.text}
              readOnly={d.closed}
              onChange={(e) =>
                write({ ...d, text: e.target.value, saved: false })
              }
            />
          </label>
          {d.closed ? (
            <>
              <Notice>
                Closed · {d.verdict} · Synthetic annotation:{" "}
                {f.family || "BENIGN"}
              </Notice>
              <Button onClick={() => request(true)}>Request assistance</Button>
              {help && (
                <Notice>
                  Local AI is offline in this prototype. The saved verdict
                  remains available.
                </Notice>
              )}
            </>
          ) : (
            <>
              <div className="row spread">
                <Button
                  tone="primary"
                  disabled={d.saved || !d.text.trim()}
                  onClick={() => write({ ...d, saved: true })}
                >
                  Save draft
                </Button>
                <select
                  aria-label="Verdict"
                  value={d.verdict}
                  onChange={(e) =>
                    write({ ...d, verdict: e.target.value, saved: false })
                  }
                >
                  <option value="">Set verdict</option>
                  <option>Benign</option>
                  <option>Suspicious</option>
                  <option>Inconclusive</option>
                </select>
                {d.verdict && d.text.trim() && (
                  <Confirm
                    title={"Close flow #" + f.id + "?"}
                    onConfirm={() => write({ ...d, saved: true, closed: true })}
                  >
                    <p>
                      {b.name} · {d.verdict}
                    </p>
                    <p>Closing makes the review read-only.</p>
                  </Confirm>
                )}
              </div>
              <small role="status">
                {d.saved
                  ? "Draft saved · "
                  : b.reviews[f.id]
                    ? "Draft in progress · "
                    : ""}
                Assistance locked until verdict
              </small>
            </>
          )}
        </>
      )}
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
