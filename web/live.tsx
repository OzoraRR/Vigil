import { useState, useEffect, useRef, useLayoutEffect } from "react";
import { createRoot } from "react-dom/client";
import { Button, Choices, Notice, FlowTable, Confirm } from "./system";
import { queues, filters, type Filters } from "./scenario";
import { DetectionEvidence, type Detection } from "./detection";
import { Assistance } from "./assistance";
import { ModelIntelligence } from "./intelligence";
import columns from "./columns.json";
import "./prototype.css";
import "./live.css";

type Stats = {
  totals: Record<string, number>;
  families: Record<string, number>;
  hours: { hour: number; decision: string; len: number }[];
  start: number;
  end: number;
};
type Batch = {
  id: number;
  name: string;
  version: string;
  created: string;
  rows: number;
  error: string | null;
  stats: Stats;
  closed: number;
  manual: number;
  drafts: number;
  bytes: number;
};
type Row = {
  flow_id: number;
  src: string;
  dst: string;
  sport: string;
  port: string;
  proto: string;
  clock: number;
  decision: string;
  family: string | null;
  binary_probability: number;
  anomaly_score: number;
  anomaly_threshold: number;
  reason: string;
  review: string;
};
type Detail = Detection & {
  flow: Omit<Row, "review"> & Detection["flow"];
  review: {
    note: string;
    revision: number;
    verdict: string;
    updated: string;
  } | null;
};
const decisions: Record<string, string> = {
  ATTACK_ALERT: "Attack alert",
  ANOMALY_REVIEW: "Anomaly review",
  UNFLAGGED: "Unflagged",
};
const protocols: Record<string, string> = {
  "6": "TCP",
  "17": "UDP",
  "1": "ICMP",
};
type QueueView = Filters & { reason: string };
const reasonLabels: Record<string, string> = {
  BOTH_POSITIVE: "Both positive",
  FUSION_ACCEPTED: "Fusion accepted",
  PCA_ONLY: "PCA only",
  FUSION_SUPPRESSED: "Fusion suppressed",
  NEITHER: "Neither",
};
const reasonDecision: Record<string, string> = {
  BOTH_POSITIVE: "ATTACK_ALERT",
  FUSION_ACCEPTED: "ATTACK_ALERT",
  PCA_ONLY: "ANOMALY_REVIEW",
  FUSION_SUPPRESSED: "UNFLAGGED",
  NEITHER: "UNFLAGGED",
};
const pages = ["Overview", "Investigations", "Imports"];
const base = "/api/ml";
const stamp = (seconds: number) =>
  new Date(Date.UTC(2017, 6, 0) + seconds * 1000)
    .toISOString()
    .slice(8, 19)
    .replace("T", " Jul ");
function storageSize(bytes: number) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + " KiB";
  return (bytes / 1048576).toFixed(2) + " MiB";
}
const format = (n: number) => n.toLocaleString("en-US");
async function api<T>(
  url: string,
  body?: BodyInit,
  name?: string,
  signal?: AbortSignal,
): Promise<T> {
  const r = await fetch(base + url, {
    signal,
    method: body === undefined ? "GET" : "POST",
    body,
    headers: {
      "x-vigil": "local",
      ...(name
        ? { "x-filename": encodeURIComponent(name) }
        : { "content-type": "application/json" }),
    },
  });
  if (!r.ok)
    throw Error(
      (await r.json().catch(() => ({}))).detail || "Local service unavailable",
    );
  return r.json();
}
function useData<T>(
  url: string,
  version = 0,
  search?: string,
): { data?: T; error?: string } {
  const key = url + "#" + version + ":" + search;
  const [value, set] = useState<{ key: string; data?: T; error?: string }>();
  useEffect(() => {
    let alive = true;
    const timer = setTimeout(
      () => {
        if (url)
          api<T>(url, search ? JSON.stringify(search) : undefined)
            .then((data) => alive && set({ key, data }))
            .catch((e) => alive && set({ key, error: e.message }));
      },
      search ? 180 : 0,
    );
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [key]);
  return value?.key === key ? value : {};
}
function go(path: string) {
  location.hash = path;
  window.scrollTo(0, 0);
}
function App() {
  const [route, nav] = useState(location.hash.slice(1));
  const [page, sub] = route.split("/");
  const [list, set] = useState<Batch[]>();
  const [error, fail] = useState("");
  const [id, choose] = useState(Number(localStorage.getItem("vigil.active")));
  const good = list?.filter((b) => !b.error) ?? [];
  const b = good.find((x) => x.id === id) ?? good[0];
  const [version, refresh] = useState(0);
  const current = pages.includes(page) || page === "Upload" ? page : pages[0];
  const previousPage = useRef(current);
  useLayoutEffect(() => {
    document.title =
      "Vigil · " + (current === "Upload" ? "Import CSV" : current);
    if (previousPage.current !== current) {
      document
        .querySelector<HTMLElement>("main h1")
        ?.focus({ preventScroll: true });
      previousPage.current = current;
    }
  }, [current]);
  function select(id: number) {
    choose(id);
    localStorage.setItem("vigil.active", String(id));
  }
  async function reload() {
    try {
      set(await api<Batch[]>("/imports"));
      fail("");
    } catch (e) {
      fail(String(e));
    }
  }
  useEffect(() => {
    void reload();
    const change = () => nav(location.hash.slice(1));
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  function open(q: string, patch: Partial<Filters> = {}) {
    if (!b) return;
    sessionStorage.removeItem("scroll" + b.id + q);
    sessionStorage.setItem("queue" + b.id, q);
    sessionStorage.setItem(
      "view" + b.id + q,
      JSON.stringify({ ...filters, ...patch }),
    );
    go("Investigations");
  }
  return (
    <div className="vigil proto live">
      <a
        className="skip"
        href="#content"
        onClick={(event) => {
          event.preventDefault();
          document.getElementById("content")?.focus();
        }}
      >
        Skip to content
      </a>
      <header className="bar">
        <div className="wrap row mast">
          <strong className="wordmark">VIGIL</strong>
          <nav aria-label="Main">
            <Choices
              label="Navigation"
              items={pages}
              value={current === "Upload" ? "Imports" : current}
              onChange={go}
            />
          </nav>
          <Button tone="quiet" onClick={() => go("Upload")}>
            + Import CSV
          </Button>
        </div>
      </header>
      <main id="content" tabIndex={-1} className="wrap">
        {error && (
          <Notice error>
            {error} <Button onClick={reload}>Retry</Button>
          </Notice>
        )}
        {current === "Upload" ? (
          <Upload reload={reload} select={select} />
        ) : (
          <>
            <div className="row spread">
              <div className="row">
                <h1 tabIndex={-1}>{current}</h1>
                {current === "Overview" && (
                  <ModelIntelligence importVersion={b?.version} />
                )}
              </div>
              {b && current !== "Imports" && (
                <select
                  aria-label="Active import"
                  value={b.id}
                  onChange={(e) => {
                    select(+e.target.value);
                    go(current);
                  }}
                >
                  {good.map((i) => (
                    <option key={i.id} value={i.id}>
                      {current === "Investigations"
                        ? "Import #" + i.id
                        : i.name + " · #" + i.id}
                    </option>
                  ))}
                </select>
              )}
            </div>
            {!list ? (
              <p role="status">Loading imports…</p>
            ) : current === "Imports" ? (
              <section className="stack section">
                <div className="row spread">
                  <small>
                    Local storage ·{" "}
                    {storageSize(list.reduce((n, i) => n + i.bytes, 0))} of
                    Parquet · Manual deletion
                  </small>
                  <Button tone="quiet" onClick={reload}>
                    Refresh
                  </Button>
                </div>
                {!list.length && <Notice>No imports yet.</Notice>}
                {list.map((i) => (
                  <div key={i.id} className="history stack bar">
                    <div className="import-row">
                      <Button
                        aria-expanded={sub === String(i.id)}
                        tone="quiet"
                        onClick={() =>
                          go(
                            sub === String(i.id)
                              ? "Imports"
                              : "Imports/" + i.id,
                          )
                        }
                      >
                        <span aria-hidden="true">
                          {sub === String(i.id) ? "▾" : "▸"}
                        </span>{" "}
                        #{i.id} · {i.name}
                      </Button>
                      <small>{i.created} UTC</small>
                      <code>{format(i.rows)} flows</code>
                      <span className={b?.id === i.id ? "accent" : ""}>
                        {i.error
                          ? i.stats
                            ? "Unavailable"
                            : "Failed"
                          : b?.id === i.id
                            ? "Completed · Active"
                            : "Completed"}
                      </span>
                    </div>
                    {sub === String(i.id) && (
                      <>
                        {i.error ? (
                          <Notice error>{i.error}</Notice>
                        ) : (
                          <>
                            <p>
                              ML {i.version} · {storageSize(i.bytes)} ·{" "}
                              {format(i.drafts)} drafts · {format(i.closed)}{" "}
                              closed reviews
                            </p>
                            <div className="row">
                              {["Overview", "Investigations"].map((p) => (
                                <Button
                                  key={p}
                                  onClick={() => {
                                    select(i.id);
                                    go(p);
                                  }}
                                >
                                  Open {p.toLowerCase()}
                                </Button>
                              ))}
                            </div>
                          </>
                        )}
                        <div>
                          <Button
                            onClick={async () => {
                              if (
                                !confirm(
                                  "Permanently delete import #" +
                                    i.id +
                                    " " +
                                    i.name +
                                    " and all local results, including " +
                                    format(i.drafts) +
                                    " drafts and " +
                                    format(i.closed) +
                                    " closed reviews? Unsaved edits for this import will also be lost. The original CSV is unaffected.",
                                )
                              )
                                return;
                              try {
                                await api("/" + i.id + "/delete", "{}");
                                for (const k of drafts.keys())
                                  if (k.startsWith("/" + i.id + "/"))
                                    drafts.delete(k);
                                for (const q of queues) {
                                  sessionStorage.removeItem(
                                    "scroll" + i.id + q,
                                  );
                                  sessionStorage.removeItem("view" + i.id + q);
                                }
                                sessionStorage.removeItem("queue" + i.id);
                                if (id === i.id) {
                                  const next = good.find(
                                    (item) => item.id !== i.id,
                                  );
                                  if (next) select(next.id);
                                  else {
                                    localStorage.removeItem("vigil.active");
                                    choose(0);
                                  }
                                }
                                await reload();
                                go("Imports");
                              } catch (e) {
                                await reload();
                                fail(String(e));
                              }
                            }}
                          >
                            Delete import
                          </Button>
                        </div>
                      </>
                    )}
                  </div>
                ))}
              </section>
            ) : !b ? (
              <section className="stack section">
                <h2>
                  {list.length
                    ? "No available datasets"
                    : "No network flows imported"}
                </h2>
                {!!list.length && (
                  <Button onClick={() => go("Imports")}>
                    Review import errors
                  </Button>
                )}
                <p>
                  Analyze a CICIDS-2017 CSV or the synthetic sample with the
                  local ML bundle.
                </p>
                <div>
                  <Button tone="primary" onClick={() => go("Upload")}>
                    Import CSV
                  </Button>
                </div>
                <a className="fixture-link" href="/legacy.html">
                  Try the sample without the ML bundle
                </a>
              </section>
            ) : current === "Overview" ? (
              <Overview b={b} open={open} />
            ) : (
              <Workspace
                key={b.id}
                b={b}
                detail={sub === "detail"}
                version={version}
                refresh={() => {
                  refresh((n) => n + 1);
                  void reload();
                }}
              />
            )}
          </>
        )}
        <footer className="row spread secondary">
          <span>Local workspace · Independent review</span>
          <span>Vigil ML 1.0.0</span>
        </footer>
      </main>
    </div>
  );
}

function Upload({
  reload,
  select,
}: {
  reload: () => Promise<void>;
  select: (n: number) => void;
}) {
  const [file, choose] = useState<File>();
  const [preview, setPreview] = useState<{
    rows: number;
    fields: number;
    version: string;
  }>();
  const [stage, setStage] = useState<"Validate" | "Analyze">();
  const [error, fail] = useState("");
  const mounted = useRef(true);
  const picker = useRef<HTMLInputElement>(null);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const step = stage ?? (preview ? "Review" : "Upload");
  const lastStage = useRef(step);
  useLayoutEffect(() => {
    if ((lastStage.current !== step || error) && !stage) {
      document
        .querySelector<HTMLElement>(
          ".wizard [role=alert], .wizard h2, .wizard .picker",
        )
        ?.focus();
    }
    lastStage.current = step;
  }, [step, stage, error]);
  function reset() {
    choose(undefined);
    setPreview(undefined);
    fail("");
  }
  async function validate(input?: File) {
    fail("");
    setPreview(undefined);
    setStage("Validate");
    try {
      if (!input) {
        const r = await fetch(base + "/sample");
        if (!r.ok) throw Error("Sample unavailable");
        input = new File([await r.blob()], "Synthetic.csv");
      }
      choose(input);
      if (!/\.csv$/i.test(input.name))
        throw Error("Choose a .csv file. Extract ZIP archives first.");
      if (!input.size)
        throw Error(
          "The file is empty. Choose a CSV with a header and flow records.",
        );
      if (input.size > 128 * 1024 * 1024)
        throw Error("File exceeds 128 MiB. Choose a smaller capture.");
      setPreview(await api("/imports?preview=true", input, input.name));
    } catch (e) {
      fail(e instanceof Error ? e.message : String(e));
    } finally {
      setStage(undefined);
    }
  }
  async function analyze(input: File) {
    fail("");
    setStage("Analyze");
    try {
      const result = await api<{ id: number }>("/imports", input, input.name);
      await reload();
      if (mounted.current && location.hash === "#Upload") {
        select(result.id);
        go("Overview");
      }
    } catch (e) {
      fail(e instanceof Error ? e.message : String(e));
      await reload();
    } finally {
      setStage(undefined);
    }
  }
  return (
    <section className="wizard stack section">
      <div className="row spread">
        <h1 tabIndex={-1}>Import CSV</h1>
        {!stage && (
          <Button tone="quiet" onClick={() => go("Imports")}>
            Cancel
          </Button>
        )}
      </div>
      <div className="row bar">
        {["Upload", "Validate", "Review", "Analyze"].map((name, i) => (
          <span
            key={name}
            aria-current={name === step ? "step" : undefined}
            className={name === step ? "accent" : "secondary"}
          >
            {i + 1} · {name}
          </span>
        ))}
      </div>
      <p>CICIDS-2017 · 3–7 July 2017 · Flow Duration in microseconds</p>
      {error && (
        <Notice error>
          <strong>{preview ? "Analysis failed" : "Validation failed"}</strong>
          <p>{error}</p>
          {preview && error.includes("ML bundle") ? (
            <a className="fixture-link" href="/legacy.html">
              Try the sample without the ML bundle
            </a>
          ) : (
            <p>
              {preview
                ? "Check Imports before retrying."
                : "Correct the file and select it again. No import was saved."}
            </p>
          )}
        </Notice>
      )}
      {file && (
        <div className="row spread">
          <h2 tabIndex={-1}>{file.name}</h2>
          <code>{storageSize(file.size)}</code>
        </div>
      )}
      {stage ? (
        <div role="status">
          <progress aria-label="Processing" />
          <p>
            {stage === "Validate"
              ? "Checking CSV records and building features…"
              : "Running ML models and saving results locally…"}
          </p>
          {stage === "Analyze" && (
            <small>
              Leaving this page does not cancel analysis. Check Imports for the
              result.
            </small>
          )}
        </div>
      ) : preview && file ? (
        <>
          <dl>
            <dt>Validated flows</dt>
            <dd>{format(preview.rows)}</dd>
            <dt>Required fields</dt>
            <dd>{preview.fields} matched</dd>
            <dt>Model</dt>
            <dd>Vigil ML {preview.version}</dd>
            <dt>Review mode</dt>
            <dd>Independent</dd>
          </dl>
          <p>
            Analysis creates a separate import. Existing datasets and reviews
            stay unchanged.
          </p>
          <div className="row spread">
            <Button onClick={reset}>Back</Button>
            <Button tone="primary" onClick={() => analyze(file)}>
              Run analysis
            </Button>
          </div>
        </>
      ) : (
        <>
          <div className="stack">
            <input
              hidden
              ref={picker}
              aria-label="Local CSV"
              type="file"
              accept=".csv"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) {
                  choose(f);
                  fail("");
                  e.target.value = "";
                }
              }}
            />
            <div>
              <Button
                className="picker"
                onClick={() => picker.current?.click()}
              >
                {file ? "Change CSV" : "Choose local CSV"}
              </Button>
            </div>
            <small>
              Comma-separated · Up to 128 MiB and 500,000 flows · One header row
            </small>
          </div>
          <div className="row">
            <Button
              tone="primary"
              disabled={!file}
              onClick={() => file && validate(file)}
            >
              Validate CSV
            </Button>
            <Button onClick={() => validate()}>Use synthetic sample</Button>
          </div>
          <details>
            <summary>Required fields ({columns.length})</summary>
            <p>
              Include each field once. Use DD/MM/YYYY HH:MM with optional
              seconds. Invalid core records stop the entire import.
            </p>
            <ul>
              {columns.map((name) => (
                <li key={name}>{name}</li>
              ))}
            </ul>
          </details>
        </>
      )}
      <small>
        Metadata, 98 features, decisions and reviews stay on this device until
        manual deletion. No original CSV copy is kept. Optional labels remain
        hidden until closure.
      </small>
    </section>
  );
}

function Overview({
  b,
  open,
}: {
  b: Batch;
  open: (q: string, patch?: Partial<Filters>) => void;
}) {
  const { totals: t, hours, families } = b.stats;
  const totals = [
    b.rows,
    t.ATTACK_ALERT || 0,
    t.ANOMALY_REVIEW || 0,
    t.UNFLAGGED || 0,
  ];
  const closed = b.closed,
    pending = totals[1] + totals[2] + b.manual - closed;
  const ranked = Object.entries(families)
    .map(([name, n]) => ({ name, n }))
    .sort((a, b) => b.n - a.n);
  const buckets = new Map<
    number,
    { alerts: number; reviews: number; flows: number }
  >();
  for (const { hour, decision, len } of hours) {
    const bucket = buckets.get(hour) ?? { alerts: 0, reviews: 0, flows: 0 };
    bucket.flows += len;
    if (decision === "ATTACK_ALERT") bucket.alerts += len;
    if (decision === "ANOMALY_REVIEW") bucket.reviews += len;
    buckets.set(hour, bucket);
  }
  const peak = Math.max(
    1,
    ...Array.from(buckets.values(), (r) => r.alerts + r.reviews),
  );
  const start = stamp(b.stats.start),
    end = stamp(b.stats.end);
  const sameDay = start.slice(0, 6) === end.slice(0, 6);
  return (
    <div className="dashboard">
      <small className="capture">
        Captured {start} – {sameDay ? end.slice(7) : end} · 2017
      </small>
      <div className="metrics section">
        {["Total flows", "Attack alerts", "Anomaly review", "Unflagged"].map(
          (k, i) => (
            <button
              key={k}
              onClick={() =>
                open(
                  [queues[2], queues[0], queues[1], queues[2]][i],
                  i === 3 ? { decision: "UNFLAGGED" } : {},
                )
              }
            >
              <span>{k}</span>
              <strong>{format(totals[i])}</strong>
            </button>
          ),
        )}
      </div>
      <div className="dashboard-grid">
        <section className="stack activity">
          <h2>Hourly activity</h2>
          {hours.length ? (
            <div className="hour-scroll">
              <table aria-label="Activity by capture hour">
                <thead>
                  <tr>
                    <th scope="col">Hour</th>
                    <th scope="col">
                      <span className="key alert-key" />
                      Alerts
                    </th>
                    <th scope="col">
                      <span className="key" />
                      Anomalies
                    </th>
                    <th scope="col">All flows</th>
                  </tr>
                </thead>
                <tbody>
                  {Array.from(buckets, ([hour, { alerts, reviews, flows }]) => {
                    const time = stamp(hour * 3600).slice(0, 12);
                    return (
                      <tr key={hour}>
                        <th scope="row">
                          <div className="hour-label">
                            <code>
                              {!sameDay && <small>{time.slice(0, 6)} </small>}
                              {time.slice(7)}
                            </code>
                            <div className="hour-track" aria-hidden="true">
                              <i
                                style={{ width: (100 * alerts) / peak + "%" }}
                              />
                              <i
                                style={{ width: (100 * reviews) / peak + "%" }}
                              />
                            </div>
                          </div>
                        </th>
                        {[alerts, reviews, flows].map((count, index) => (
                          <td key={index} data-label={queues[index]}>
                            {count ? (
                              <button
                                aria-label={
                                  time +
                                  " · " +
                                  format(count) +
                                  " " +
                                  queues[index]
                                }
                                onClick={() =>
                                  open(queues[index], { hour: String(hour) })
                                }
                              >
                                {format(count)}
                              </button>
                            ) : (
                              <span className="secondary">0</span>
                            )}
                          </td>
                        ))}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <small>No capture hours available.</small>
          )}
        </section>
        <div className="dashboard-side">
          <section className="stack section">
            <h2>Investigations</h2>
            <div className="row spread">
              <span>
                Open <code>{format(pending)}</code>
              </span>
              <span>
                Closed <code>{format(closed)}</code>
              </span>
            </div>
            {!!(pending + closed) && (
              <progress
                value={closed}
                max={pending + closed}
                aria-label="Closed investigations"
              />
            )}
            {!!b.manual && (
              <small>
                Includes {format(b.manual)} manually opened{" "}
                {b.manual === 1 ? "flow" : "flows"}.
              </small>
            )}
            {pending + closed ? (
              <div className="row">
                {!!pending && (
                  <Button
                    tone="primary"
                    onClick={() => open(queues[2], { status: "Open" })}
                  >
                    Continue investigation →
                  </Button>
                )}
                {!!closed && (
                  <Button
                    tone="quiet"
                    onClick={() => open(queues[2], { status: "Closed" })}
                  >
                    View closed
                  </Button>
                )}
              </div>
            ) : (
              <small>No investigations started.</small>
            )}
          </section>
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
                    <code>{format(n)}</code>
                  </button>
                ))}
              {!totals[1] && <small>No attack alerts.</small>}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

function Workspace({
  b,
  version,
  refresh,
  detail,
}: {
  b: Batch;
  version: number;
  refresh: () => void;
  detail: boolean;
}) {
  const [q, setQ] = useState(
    sessionStorage.getItem("queue" + b.id) || queues[0],
  );
  const viewKey = "view" + b.id + q;
  const scrollKey = "scroll" + b.id + q;
  const scroller = useRef<HTMLDivElement>(null);
  const searchBox = useRef<HTMLInputElement>(null);
  const panel = useRef<HTMLElement>(null);
  const wasDetail = useRef(false);
  const focusAfterSave = useRef<number | null>(null);
  const result = useRef<HTMLDivElement>(null);
  function restoreFocus(id: number, control: HTMLElement | null) {
    if (!control || focusAfterSave.current !== id) return;
    focusAfterSave.current = null;
    if (document.activeElement === document.body) control.focus();
  }
  const [completed, report] = useState<{ id: number; closed: boolean }>();
  function prior(queue: string): QueueView {
    return {
      ...filters,
      reason: "",
      ...JSON.parse(sessionStorage.getItem("view" + b.id + queue) ?? "{}"),
    };
  }
  const [v, set] = useState(() => prior(q));
  const all = q === queues[2];
  const decision = all
    ? v.decision
    : q === queues[0]
      ? "ATTACK_ALERT"
      : "ANOMALY_REVIEW";
  function persist(next: QueueView) {
    sessionStorage.setItem(viewKey, JSON.stringify(next));
    set(next);
  }
  function change(p: Partial<QueueView>) {
    report(undefined);
    const next = { ...v, page: 0, id: 0, ...p };
    if (p.decision !== undefined) {
      next.reason = "";
      next.family = "";
    }
    if (p.family && reasonDecision[next.reason] !== "ATTACK_ALERT")
      next.reason = "";
    if (p.reason && reasonDecision[p.reason] !== "ATTACK_ALERT")
      next.family = "";
    sessionStorage.removeItem(scrollKey);
    persist(next);
  }
  function resetQuery() {
    change(filters);
    searchBox.current?.focus();
  }
  const params = new URLSearchParams({
    page: String(v.page),
    size: "25",
    hour: v.hour || "-1",
    decision,
    status: v.status,
    sort: v.sort,
    proto: v.proto,
    family: v.family,
    reason: v.reason,
  });
  const { data, error } = useData<{ rows: Row[]; total: number; page: number }>(
    "/" + b.id + "/flows?" + params,
    version,
    v.q,
  );
  const rows = data?.rows ?? [];
  const selected = rows.find((r) => r.flow_id === v.id) ?? rows[0];
  const active = !!(v.family || v.hour || v.proto || v.decision || v.reason);
  const filtered = active || v.q || v.status !== "All" || v.sort !== "Newest";
  const reasons = Object.keys(reasonLabels).filter(
    (key) => !decision || reasonDecision[key] === decision,
  );
  const multiDay =
    stamp(b.stats.start).slice(0, 6) !== stamp(b.stats.end).slice(0, 6);
  useLayoutEffect(() => {
    if (!data) return;
    const el = scroller.current;
    if (el) el.scrollTop = Number(sessionStorage.getItem(scrollKey) ?? 0);
    if (
      detail !== wasDetail.current &&
      matchMedia("(max-width:68rem)").matches
    ) {
      if (detail && selected) panel.current?.focus();
      else if (wasDetail.current && focusAfterSave.current === null)
        el?.querySelector<HTMLButtonElement>(".current button")?.focus();
    }
    wasDetail.current = detail;
    if (completed)
      restoreFocus(
        completed.id,
        result.current?.querySelector("button") ?? null,
      );
    if (focusAfterSave.current !== selected?.flow_id)
      focusAfterSave.current = null;
    if (data.page !== v.page || (v.id && selected?.flow_id !== v.id)) {
      persist({ ...v, page: data.page, id: selected?.flow_id ?? 0 });
    }
  }, [data, scrollKey, detail]);
  function select(fid: number, keyboard: boolean) {
    report(undefined);
    persist({ ...v, id: fid });
    if (!detail && matchMedia("(max-width:68rem)").matches)
      go("Investigations/detail");
    else if (keyboard) panel.current?.focus();
  }
  useEffect(() => {
    function press(e: KeyboardEvent) {
      if (
        e.ctrlKey ||
        e.altKey ||
        e.metaKey ||
        document.querySelector("dialog[open]") ||
        (e.target as Element)?.closest("input,select,textarea")
      )
        return;
      if (
        e.key === "/" &&
        !detail &&
        (e.target as Element)?.closest(".show-list")
      ) {
        e.preventDefault();
        searchBox.current?.focus();
      }
      if (
        !selected ||
        !scroller.current?.contains(e.target as Node) ||
        !["j", "k", "ArrowDown", "ArrowUp"].includes(e.key)
      )
        return;
      e.preventDefault();
      const next =
        rows[
          rows.indexOf(selected) + (["j", "ArrowDown"].includes(e.key) ? 1 : -1)
        ];
      if (next) {
        persist({ ...v, id: next.flow_id });
        if (!detail)
          scroller.current
            ?.querySelectorAll<HTMLButtonElement>("tbody button")
            [rows.indexOf(next)]?.focus();
      }
    }
    window.addEventListener("keydown", press);
    return () => window.removeEventListener("keydown", press);
  });
  const opts = (
    k: "status" | "hour" | "sort" | "proto" | "decision" | "family" | "reason",
    label: string,
    entries: string[],
    labels: Record<string, string> = {},
  ) => (
    <select
      aria-label={label}
      value={v[k]}
      onChange={(e) => change({ [k]: e.target.value })}
    >
      {k !== "sort" && k !== "status" && <option value="">{label}</option>}
      {entries.map((e) => (
        <option key={e} value={e}>
          {k === "hour" ? stamp(+e * 3600).slice(0, 12) : (labels[e] ?? e)}
        </option>
      ))}
    </select>
  );
  return (
    <div className={detail && selected ? "show-detail" : "show-list"}>
      <div className="row spread section tabs">
        <Choices
          items={queues}
          counts={[
            b.stats.totals.ATTACK_ALERT ?? 0,
            b.stats.totals.ANOMALY_REVIEW ?? 0,
            b.rows,
          ].map(format)}
          label="Queue"
          value={q}
          onChange={(name) => {
            sessionStorage.setItem("queue" + b.id, name);
            report(undefined);
            setQ(name);
            set(prior(name));

            go("Investigations");
          }}
        />
        <small role="status">
          {error
            ? "Query failed"
            : data
              ? format(data.total) + " matching flows"
              : "Loading…"}
        </small>
      </div>
      {completed && (
        <div ref={result} className="row spread review-result bar">
          <small role="status">
            Flow #{completed.id} ·{" "}
            {completed.closed ? "Review closed" : "Investigation started"}
          </small>
          <Button
            tone="quiet"
            onClick={() => {
              change({ ...filters, q: "#" + completed.id });
              if (matchMedia("(max-width:68rem)").matches)
                go("Investigations/detail");
            }}
          >
            View flow #{completed.id}
          </Button>
        </div>
      )}
      <div className="split">
        <section className="stack">
          <div className="row queue-tools">
            <input
              className="search"
              type="search"
              ref={searchBox}
              aria-label="Search"
              maxLength={100}
              placeholder="Flow #, IP or port"
              value={v.q}
              onChange={(e) => change({ q: e.target.value })}
            />
            {opts(
              "status",
              "Status",
              all
                ? ["All", "Open", "Closed", "Unreviewed"]
                : ["All", "Open", "Closed"],
              { All: "All statuses" },
            )}
            {opts(
              "sort",
              "Sort",
              ["Newest", "Oldest", "Open first", "Probability", "PCA error"],
              {
                Probability: "Attack probability ↓",
                "PCA error": "PCA error ↓",
              },
            )}
          </div>
          <details key={q} open={active || undefined} className="queue-filters">
            <summary>Filters{active ? " · Active" : ""}</summary>
            <div className="row">
              {all &&
                opts("decision", "Decision", Object.keys(decisions), decisions)}
              {(!decision || decision === "ATTACK_ALERT") &&
                opts("family", "Family", Object.keys(b.stats.families).sort())}
              {reasons.length > 1 &&
                opts("reason", "Reason", reasons, reasonLabels)}
              {opts("hour", "Hour", [
                ...new Set(b.stats.hours.map((r) => String(r.hour))),
              ])}
              {opts(
                "proto",
                "Protocol",
                [...Object.keys(protocols), "Other"],
                protocols,
              )}
            </div>
            <small>Exact search · #42 · ip:192.0.2.1 · port:443</small>
          </details>
          {filtered && (
            <div className="row spread filter-state">
              <small>
                {[
                  v.q && "Search",
                  v.status !== "All" && v.status,
                  decisions[v.decision],
                  v.family,
                  reasonLabels[v.reason],
                  v.hour && stamp(+v.hour * 3600).slice(0, 12),
                  protocols[v.proto] ?? v.proto,
                  v.sort !== "Newest" && v.sort,
                ]
                  .filter(Boolean)
                  .join(" · ")}
              </small>
              <Button tone="quiet" onClick={resetQuery}>
                Reset
              </Button>
            </div>
          )}
          {error ? (
            <Notice error>{error}</Notice>
          ) : !data ? (
            <progress aria-label="Loading" />
          ) : !selected ? (
            <Notice>
              No matching flows.{" "}
              <Button onClick={resetQuery}>Clear filters</Button>
            </Notice>
          ) : (
            <>
              <button
                className="skip skip-review"
                onClick={() => panel.current?.focus()}
              >
                Skip to investigation
              </button>
              <div
                className="flow-scroll"
                ref={scroller}
                onScroll={(e) =>
                  sessionStorage.setItem(
                    scrollKey,
                    String(e.currentTarget.scrollTop),
                  )
                }
              >
                <FlowTable
                  selected={selected.flow_id}
                  heading={
                    all
                      ? "Decision"
                      : q === queues[0]
                        ? "Prediction"
                        : "PCA error"
                  }
                  onPick={select}
                  rows={rows.map((r) => {
                    const attack = r.decision === "ATTACK_ALERT";
                    const anomaly = r.decision === "ANOMALY_REVIEW";
                    const probability =
                      "P(attack) " + r.binary_probability.toFixed(5);
                    const pca = "PCA " + r.anomaly_score.toFixed(5);
                    const cutoff = "Cutoff " + r.anomaly_threshold.toFixed(5);
                    const summary = attack
                      ? (r.family ?? "Attack alert")
                      : anomaly && !all
                        ? pca
                        : decisions[r.decision];
                    let evidence = attack
                      ? probability
                      : anomaly
                        ? all
                          ? pca + " · " + cutoff
                          : cutoff
                        : reasonLabels[r.reason];
                    if (v.sort === "Probability")
                      evidence =
                        anomaly && !all
                          ? cutoff + " · " + probability
                          : probability;
                    if (v.sort === "PCA error" && !anomaly) evidence = pca;
                    return {
                      id: r.flow_id,
                      time: multiDay
                        ? stamp(r.clock).replace("Jul ", "Jul\n")
                        : stamp(r.clock).slice(-8),
                      protocol: protocols[Number(r.proto)] ?? r.proto,
                      status: r.review,
                      summary,
                      evidence,
                    };
                  })}
                />
              </div>
              <div className="row spread">
                <small>
                  {format(data.page * 25 + 1)}–
                  {format(data.page * 25 + rows.length)} of {format(data.total)}
                </small>
                <div className="row">
                  <Button
                    disabled={!data.page}
                    onClick={() => change({ page: data.page - 1 })}
                  >
                    Previous
                  </Button>
                  <Button
                    disabled={(data.page + 1) * 25 >= data.total}
                    onClick={() => change({ page: data.page + 1 })}
                  >
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </section>
        <section
          className="stack review-panel"
          tabIndex={-1}
          ref={panel}
          aria-label={
            selected
              ? "Flow investigation #" + selected.flow_id
              : "Flow investigation"
          }
        >
          <button
            type="button"
            className="back"
            onClick={() => go("Investigations")}
          >
            ← Back to flows
          </button>
          {selected ? (
            <Panel
              key={selected.flow_id}
              b={b}
              id={selected.flow_id}
              version={version}
              restoreFocus={restoreFocus}
              saved={(closed, manual, active) => {
                if (active) focusAfterSave.current = selected.flow_id;
                if (
                  active &&
                  ((manual && v.status === "Unreviewed") ||
                    (closed && v.status === "Open"))
                ) {
                  report({ id: selected.flow_id, closed });
                  const index = rows.indexOf(selected);
                  const next = rows[index + 1] ?? rows[index - 1];
                  persist({ ...v, id: next?.flow_id ?? 0 });
                  if (detail) go("Investigations");
                }
                refresh();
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
type Draft = { text: string; verdict: string; revision: number };
const drafts = new Map<string, Draft>();
function Panel({
  b,
  id,
  version,
  saved,
  restoreFocus,
}: {
  restoreFocus: (id: number, control: HTMLElement | null) => void;
  b: Batch;
  id: number;
  version: number;
  saved: (closed: boolean, manual: boolean, active: boolean) => void;
}) {
  const url = "/" + b.id + "/flows/" + id;
  const mounted = useRef(true);
  useLayoutEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const [retry, reload] = useState(0);
  const { data, error } = useData<Detail>(url, version + retry);
  const [draft, edit] = useState(drafts.get(url));
  const [busy, wait] = useState(false);
  const [failure, fail] = useState("");
  if (error)
    return (
      <Notice error>
        {error} <Button onClick={() => reload((n) => n + 1)}>Retry</Button>
      </Notice>
    );
  if (!data) return <progress aria-label="Reading evidence" />;
  const { flow: f, review: r } = data;
  const closed = !!r?.verdict;
  const manual = f.decision === "UNFLAGGED" && !r;
  const stored = {
    text: r?.note ?? "",
    verdict: r?.verdict ?? "",
    revision: r?.revision ?? 0,
  };
  const conflict = draft && draft.revision !== stored.revision;
  const d = closed || !draft ? stored : draft;
  const dirty = d.text !== stored.text;
  function update(next?: Draft) {
    if (next) drafts.set(url, next);
    else drafts.delete(url);
    edit(next);
    fail("");
  }
  function change(delta: Partial<Draft>) {
    const next = { ...d, ...delta };
    update(
      next.text === stored.text && !next.verdict && !conflict
        ? undefined
        : next,
    );
  }
  async function submit(final = false) {
    wait(true);
    fail("");
    try {
      const { revision } = await api<{ revision: number }>(
        url,
        JSON.stringify({ ...d, verdict: final ? d.verdict : "" }),
      );
      if (drafts.get(url) === draft)
        update(!final && d.verdict ? { ...d, revision } : undefined);
      saved(final, manual, mounted.current);
    } catch (e) {
      fail(e instanceof Error ? e.message : String(e));
      reload((n) => n + 1);
    } finally {
      wait(false);
    }
  }
  const endpoint = (address: string, port: string) =>
    (address.includes(":") ? "[" + address + "]" : address) + ":" + port;
  return (
    <>
      <div className="row spread">
        <h2>
          Flow <span className="accent">#{id}</span>
        </h2>
        <small>
          {closed ? "Closed · " + r?.verdict : manual ? "Unreviewed" : "Open"}
        </small>
      </div>
      <div className="flow-context">
        <small>
          Import #{b.id} · CSV record {format(id + 1)} · {stamp(f.clock)} ·{" "}
          {protocols[Number(f.proto)] ?? f.proto}
        </small>
        <code>
          {endpoint(f.src, f.sport)} → {endpoint(f.dst, f.port)}
        </code>
      </div>
      <DetectionEvidence data={data} title={decisions[f.decision]} />
      {failure && !conflict && <Notice error>{failure}</Notice>}
      {conflict && (
        <Notice error>
          <strong>
            {closed ? "Review already closed" : "A newer draft was saved"}
          </strong>
          <p>
            {closed
              ? "Your unsaved text is shown below for copying."
              : "Compare the saved note below with your edits before continuing."}
          </p>
          <p className="note-copy" tabIndex={0}>
            {closed ? draft.text : stored.text}
          </p>
          <div className="row">
            {!closed && (
              <Button
                onClick={() => update({ ...draft, revision: stored.revision })}
              >
                Keep my edits
              </Button>
            )}
            <Button onClick={() => update()}>Discard my edits</Button>
          </div>
        </Notice>
      )}
      {manual ? (
        <Button disabled={busy} onClick={() => submit()}>
          Start investigation
        </Button>
      ) : (
        <>
          <label className="note-label">
            <strong>Investigation notes</strong>
            <textarea
              ref={
                closed || !r?.note
                  ? (node) => restoreFocus(id, node)
                  : undefined
              }
              aria-describedby={closed ? undefined : "review-status"}
              rows={4}
              value={d.text}
              maxLength={10000}
              disabled={busy}
              readOnly={closed}
              onChange={(e) => change({ text: e.target.value })}
              placeholder="What did you observe? What supports your verdict?"
            />
          </label>
          {closed ? (
            <>
              <Notice>
                Dataset annotation · {String(f.annotation || "Unavailable")}
              </Notice>
              <small>Closed {r?.updated} UTC</small>
              <Assistance
                key={url + "#" + stored.revision}
                batch={b.id}
                flow={id}
                revision={stored.revision}
                load={(signal) => api(url + "/advice", "", undefined, signal)}
              />
            </>
          ) : (
            <>
              <div className="row spread review-actions">
                <Button
                  disabled={busy || !!conflict || !dirty || !d.text.trim()}
                  onClick={() => submit()}
                >
                  Save draft
                </Button>
                <select
                  ref={(node) => restoreFocus(id, node)}
                  aria-describedby="review-status"
                  aria-label="Verdict"
                  value={d.verdict}
                  disabled={busy || !!conflict}
                  onChange={(e) => change({ verdict: e.target.value })}
                >
                  <option value="">Set verdict</option>
                  <option>Benign</option>
                  <option>Suspicious</option>
                  <option>Inconclusive</option>
                </select>
                {d.verdict && d.text.trim() && !busy && !conflict && (
                  <Confirm
                    title={"Close flow #" + id + "?"}
                    onConfirm={() => submit(true)}
                  >
                    <p>
                      Import #{b.id} · Flow #{id} · <strong>{d.verdict}</strong>
                    </p>
                    <p className="note-copy" tabIndex={0}>
                      {d.text}
                    </p>
                    <p>
                      This saves your notes and permanently locks the verdict.
                    </p>
                  </Confirm>
                )}
              </div>
              <div className="row spread">
                <small id="review-status" role="status">
                  {busy
                    ? "Saving…"
                    : !d.text.trim()
                      ? "Notes required to close"
                      : dirty || !r
                        ? "Unsaved changes"
                        : "Draft saved · " + r.updated + " UTC"}
                  {d.verdict && " · Verdict pending"}
                </small>
                {draft && !busy && !conflict && (
                  <Button
                    tone="quiet"
                    onClick={() => {
                      if (
                        !dirty ||
                        confirm("Discard unsaved edits for flow #" + id + "?")
                      )
                        update();
                    }}
                  >
                    Discard edits
                  </Button>
                )}
              </div>
              <small>Annotation and assistance locked until verdict</small>
            </>
          )}
        </>
      )}
    </>
  );
}
window.addEventListener("beforeunload", (e) => {
  if (drafts.size) e.preventDefault();
});
createRoot(document.getElementById("root")!).render(<App />);
