import { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Shield,
  Upload,
  Activity,
  Inbox,
  FileCheck2,
  X,
  ChevronRight,
  Lock,
  ScanLine,
  Database,
  ArrowUpRight,
} from "lucide-react";
import "./style.css";
type Batch = {
  id: number;
  accepted: number;
  rejected: number;
  errors: [number, string][];
  model: string;
  independent: boolean;
  created: string;
  sha256: string;
  profile: string;
};
type Alert = { id: number; record: number; verdict: string; score: number };
type Detail = Alert & {
  revision: number;
  note: string;
  reviewer: string;
  updated: string;
  threshold: number;
  margin: number;
  event: string;
  label: string;
  advice: Record<string, string>;
  evidence: Record<string, number[]>;
};
async function api(path: string, body?: unknown) {
  const r = await fetch(
    "/api/" + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "content-type": "application/json", "x-vigil": "local" },
          body: JSON.stringify(body),
        },
  );
  const v = await r.json();
  if (!r.ok) throw Error(v.detail || "Request failed");
  return v;
}
const fmt = (v: number) => +v.toPrecision(4);
function App() {
  const [batches, setB] = useState<Batch[]>([]),
    [bid, choose] = useState(0),
    [alerts, setA] = useState<Alert[]>([]),
    [d, setD] = useState<Detail>(),
    [filter, setF] = useState("All"),
    [error, err] = useState(""),
    [busy, wait] = useState(false);
  const [form, set] = useState({
    content: "",
    profile: "mapped",
    duration: "seconds",
    forward: "sent",
    backward: "received",
    unit: "s",
    independent: true,
  });
  const [preview, show] = useState<Record<string, string>>();
  const modal = useRef<HTMLDialogElement>(null);
  const b = batches.find((x) => x.id === bid);
  async function task(fn: () => Promise<void>) {
    err("");
    wait(true);
    try {
      await fn();
    } catch (e) {
      err(String(e));
    } finally {
      wait(false);
    }
  }
  async function select(id: number) {
    choose(id);
    setD(undefined);
    setF("All");
    const list = id ? await api("alerts/" + id) : [];
    setA(list);
    if (list.length) setD(await api("detail/" + list[0].id));
  }
  async function load(id?: number) {
    const list = await api("batches");
    setB(list);
    await select(id || list[0]?.id || 0);
  }
  useEffect(() => {
    task(() => load());
  }, []);
  const closed = alerts.filter((a) => a.verdict).length;
  function update(changes: Partial<typeof form>) {
    set({ ...form, ...changes });
    show(undefined);
  }
  function open() {
    err("");
    show(undefined);
    modal.current?.showModal();
  }
  async function sample() {
    update({
      content: await api("sample"),
      duration: "seconds",
      forward: "sent",
      backward: "received",
      profile: "mapped",
      unit: "s",
    });
    open();
  }
  const visible = alerts.filter(
    (a) => filter === "All" || (filter === "Closed") === !!a.verdict,
  );
  return (
    <>
      <header>
        <div className="brand">
          <Shield />
          Vigil
        </div>
        <span className="nav">
          <ScanLine size={17} /> Investigations
        </span>
        <span className="end">
          <i /> Local workspace
        </span>
      </header>
      <main>
        <div className="row">
          <div>
            <small>SECURITY OPERATIONS</small>
            <h1>Investigations</h1>
          </div>
          <button className="primary" onClick={open}>
            <Upload size={16} />
            Import CSV
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
        <fieldset disabled={busy}>
          {!b ? (
            <section className="empty">
              <div className="symbol">
                <Activity size={42} />
              </div>
              <h2>Start an investigation</h2>
              <p>
                Import network flows or explore a synthetic capture.
                <br />
                Review the evidence and record your verdict locally.
              </p>
              <button className="primary" onClick={() => task(sample)}>
                Explore sample <ArrowUpRight size={16} />
              </button>
            </section>
          ) : (
            <>
              <div className="row info">
                <select
                  aria-label="Capture"
                  value={bid}
                  onChange={(e) => task(() => select(+e.target.value))}
                >
                  {batches.map((x) => (
                    <option key={x.id} value={x.id}>
                      Import #{x.id} · {x.created} UTC
                    </option>
                  ))}
                </select>
                <span>
                  {b.independent ? "Independent review" : "Assisted review"} ·{" "}
                  {b.model || "No valid flows"}
                </span>
              </div>
              <div className="stats">
                {[
                  [Database, "Accepted flows", b.accepted],
                  [Activity, "Rejected rows", b.rejected],
                  [Inbox, "Open alerts", alerts.length - closed],
                  [FileCheck2, "Reviewed", closed],
                ].map(([Icon, label, n]: any) => (
                  <section key={label}>
                    <Icon size={21} />
                    <div>
                      {label}
                      <strong>{n}</strong>
                    </div>
                  </section>
                ))}
              </div>
              <details>
                <summary>
                  Import report · {b.profile}{" "}
                  {b.profile !== "D-hybrid"
                    ? "· Synthetic baseline, unevaluated source"
                    : "· Experimental detector, historical FPR 8.01%"}
                </summary>
                <p>SHA-256 · {b.sha256}</p>
                {b.errors.map(([i, e]) => (
                  <div key={i}>
                    Record {i} · {e}
                  </div>
                ))}
              </details>
              <div className="grid">
                <section>
                  <div className="row">
                    <h2>Alert queue</h2>
                    <span>{visible.length}</span>
                  </div>
                  <div className="tabs">
                    {["All", "Open", "Closed"].map((f) => (
                      <button
                        key={f}
                        aria-pressed={filter === f}
                        onClick={() => setF(f)}
                      >
                        {f}
                      </button>
                    ))}
                  </div>
                  <div className="list">
                    {visible.map((a) => (
                      <button
                        key={a.id}
                        aria-pressed={a.id === d?.id}
                        className={a.id === d?.id ? "selected" : ""}
                        onClick={() =>
                          task(async () => setD(await api("detail/" + a.id)))
                        }
                      >
                        <span>
                          <b>Flow #{a.record}</b>
                          <em>{a.verdict || "Open"}</em>
                        </span>
                        <span className="score">{a.score.toFixed(4)}</span>
                        <ChevronRight size={15} />
                      </button>
                    ))}
                    {!visible.length && <p>No matching alerts</p>}
                  </div>
                </section>
                <section>
                  {d ? (
                    <>
                      <div className="row">
                        <h2>Flow #{d.record}</h2>
                        <span className="pill">{d.verdict || "Open"}</span>
                      </div>
                      <p>
                        Alert #{d.id} · Import #{bid} · Record {d.record}{" "}
                        {d.event}
                      </p>
                      <div className="metrics">
                        {["Score", "Threshold", "Margin"].map((k, i) => (
                          <div key={k}>
                            {k}
                            <b>
                              {[d.score, d.threshold, d.margin][i].toFixed(5)}
                            </b>
                          </div>
                        ))}
                      </div>
                      <h3>Flow evidence</h3>
                      <div
                        className="scroll"
                        tabIndex={0}
                        role="region"
                        aria-label="Flow evidence"
                      >
                        <table>
                          <thead>
                            <tr>
                              <th>Feature</th>
                              <th>Observed</th>
                              <th>Median</th>
                              <th>P95</th>
                            </tr>
                          </thead>
                          <tbody>
                            {Object.entries(d.evidence).map(([k, row]) => (
                              <tr key={k}>
                                <td>{k}</td>
                                {row.map((v, i) => (
                                  <td
                                    key={i}
                                    className={!i && v > row[2] ? "high" : ""}
                                  >
                                    {fmt(v)}
                                    {!i && v > row[2] ? " ↑" : ""}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      <p>
                        An arrow marks values above the reference P95. An
                        anomaly alone cannot confirm an attack.
                      </p>
                    </>
                  ) : (
                    <p>Select an alert to inspect evidence.</p>
                  )}
                </section>
                <section>
                  <h2>Analyst review</h2>
                  {d && (
                    <>
                      <label>
                        Reviewer
                        <input
                          disabled={!!d.verdict}
                          value={d.reviewer}
                          onChange={(e) =>
                            setD({ ...d, reviewer: e.target.value })
                          }
                        />
                      </label>
                      <label>
                        Investigation notes
                        <textarea
                          placeholder="What supports your decision?"
                          disabled={!!d.verdict}
                          value={d.note}
                          onChange={(e) => setD({ ...d, note: e.target.value })}
                        />
                      </label>
                      {d.verdict ? (
                        <p>
                          Closed · {d.verdict}
                          <br />
                          {d.updated} UTC
                          <br />
                          Dataset annotation · {d.label || "Unavailable"}
                        </p>
                      ) : (
                        <form
                          key={d.id}
                          onSubmit={(e) => {
                            e.preventDefault();
                            const verdict = new FormData(e.currentTarget).get(
                              "verdict",
                            );
                            task(async () => {
                              const r = await api("review/" + d.id, {
                                note: d.note,
                                reviewer: d.reviewer,
                                revision: d.revision,
                                verdict,
                              });
                              setD(r);
                              setA(await api("alerts/" + bid));
                            });
                          }}
                        >
                          <label>
                            Verdict
                            <select name="verdict">
                              <option value="">Keep open</option>
                              {["Benign", "Suspicious", "Inconclusive"].map(
                                (v) => (
                                  <option key={v}>{v}</option>
                                ),
                              )}
                            </select>
                          </label>
                          <button className="primary wide">Save review</button>
                          <p>A verdict closes the review permanently.</p>
                        </form>
                      )}
                      <hr />
                      <h3>Local assistance</h3>
                      {b.independent && !d.verdict ? (
                        <p>
                          <Lock size={13} /> Locked until you save a verdict.
                        </p>
                      ) : (
                        <>
                          {[false, true].map((live) => (
                            <button
                              key={String(live)}
                              onClick={() =>
                                task(async () =>
                                  setD({
                                    ...d,
                                    advice: await api(
                                      "advice/" + d.id + "?live=" + live,
                                      {},
                                    ),
                                  }),
                                )
                              }
                            >
                              {live ? "Local AI" : "Simulation"}
                            </button>
                          ))}
                          {d.advice &&
                            Object.entries(d.advice).map(([k, v]) => (
                              <p key={k}>
                                <b>{k}</b> · {String(v)}
                              </p>
                            ))}
                        </>
                      )}
                    </>
                  )}
                </section>
              </div>
            </>
          )}
        </fieldset>
      </main>
      <dialog aria-label="Import flows" ref={modal} onClose={() => err("")}>
        <div className="row">
          <h2>Import flows</h2>
          <button aria-label="Close" onClick={() => modal.current?.close()}>
            <X size={16} />
          </button>
        </div>
        <fieldset disabled={busy}>
          <input
            type="file"
            accept=".csv"
            aria-label="CSV"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file)
                task(async () => {
                  if (file.size > 8000000) throw Error("Maximum 8 MB");
                  update({ content: await file.text() });
                });
              e.target.value = "";
            }}
          />
          <button onClick={() => task(sample)}>Use synthetic sample</button>
          <p>{form.content.length} characters · Up to 10,000 records</p>
          <label>
            Profile
            <select
              value={form.profile}
              onChange={(e) => update({ profile: e.target.value })}
            >
              <option value="mapped">Mapped · synthetic IF</option>
              <option value="CIC">CICIDS2017 · synthetic IF</option>
              <option>D-hybrid</option>
            </select>
          </label>
          {form.profile === "mapped" && (
            <div className="columns">
              {(["duration", "forward", "backward"] as const).map((k) => (
                <label key={k}>
                  {k}
                  <input
                    value={form[k]}
                    onChange={(e) => update({ [k]: e.target.value })}
                  />
                </label>
              ))}
              <label>
                Unit
                <select
                  value={form.unit}
                  onChange={(e) => update({ unit: e.target.value })}
                >
                  <option>s</option>
                  <option>us</option>
                </select>
              </label>
            </div>
          )}
          <label>
            <input
              type="checkbox"
              checked={form.independent}
              onChange={(e) => update({ independent: e.target.checked })}
            />{" "}
            Independent review
          </label>
          {preview && (
            <details open>
              <summary>
                Mapping · {form.profile === "mapped" ? form.unit : "us"} →
                seconds
              </summary>
              {Object.entries(preview).map(([k, v]) => (
                <div key={k}>
                  {v} → {k}
                </div>
              ))}
            </details>
          )}
          {error && <p role="alert">{error}</p>}
          <button
            className="primary wide"
            disabled={!form.content}
            onClick={() =>
              task(async () => {
                if (!preview)
                  return show((await api("import?preview=true", form)).mapping);
                await load(await api("import", form));
                modal.current?.close();
                update({ content: "" });
              })
            }
          >
            {preview ? "Run investigation" : "Preview mapping"}
          </button>
        </fieldset>
      </dialog>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
