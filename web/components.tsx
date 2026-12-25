import { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Button,
  Choices,
  Confirm,
  Evidence,
  FlowTable,
  Notice,
} from "./system";

const queues = ["Attack alerts", "Anomaly review", "All flows"];
const samples = [
  ["Botnet", 0.9821, 0.0832],
  ["Reconnaissance", 0.9342, 0.0221],
  ["", 0.004, 0.1284],
  ["Web Attack", 0.9742, 0.0812],
  ["", 0.0034, 0.0032],
  ["DoS", 0.9924, 0.1856],
  ["DDoS", 0.9954, 0.1465],
  ["", 0.0141, 0.2015],
  ["Brute Force", 0.9011, 0.0236],
  ["", 0.0012, 0.027],
  ["Botnet", 0.9834, 0.127],
  ["DoS", 0.9921, 0.098],
] as const;
const flows = samples.map(([family, p, s], i) => ({
  id: 1047 - i,
  time: "10:34:" + String(55 - i * 4).padStart(2, "0"),
  protocol: i === 4 ? "UDP" : "TCP",
  family,
  p,
  s,
  decision: family
    ? "Attack alert"
    : s > 0.0699615627527237
      ? "Anomaly review"
      : "Unflagged",
}));
type Draft = { text: string; verdict: string; closed: boolean; saved: boolean };
const empty: Draft = { text: "", verdict: "", closed: false, saved: false };

function Library() {
  const [section, show] = useState("Investigation");
  const [queue, setQueue] = useState(queues[0]);
  const [search, find] = useState("");
  const [status, filter] = useState("All");
  const [id, pick] = useState(1047);
  const [drafts, store] = useState<Record<number, Draft>>({});
  const rows = flows
    .filter(
      (f) =>
        queue === queues[2] ||
        (queue === queues[0] ? !!f.family : f.decision === "Anomaly review"),
    )
    .filter((f) => String(f.id).includes(search.trim().replace(/^#/, "")))
    .filter(
      (f) =>
        status === "All" ||
        status ===
          (drafts[f.id]?.closed
            ? "Closed"
            : f.decision === "Unflagged" && !drafts[f.id]
              ? "Unreviewed"
              : "Open"),
    )
    .map((f) => ({
      ...f,
      summary:
        queue === queues[0]
          ? f.family
          : queue === queues[1]
            ? f.s.toFixed(4)
            : f.decision,
    }));
  const item = rows.find((r) => r.id === id) ?? rows[0];
  const draft = item && drafts[item.id];
  const d = draft ?? empty;
  function update(changes: Partial<Draft>) {
    store({ ...drafts, [item.id]: { ...d, saved: false, ...changes } });
  }
  function reset() {
    find("");
    filter("All");
  }
  return (
    <div className="vigil">
      <header className="bar">
        <div className="wrap row mast">
          <strong className="wordmark">VIGIL</strong>
          <Choices
            label="Component examples"
            items={["Investigation", "Controls", "States"]}
            value={section}
            onChange={show}
          />
        </div>
      </header>
      <main className="wrap">
        <div className="row spread">
          <h1>{section === "Investigation" ? "Investigations" : section}</h1>
          <small>Component preview · Synthetic data</small>
        </div>
        {section === "Investigation" ? (
          <>
            <div className="row spread bar" style={{ marginTop: 16 }}>
              <Choices
                label="Queue type"
                items={queues}
                value={queue}
                onChange={(q) => {
                  setQueue(q);
                  reset();
                }}
              />
              <small>{rows.length} matching flows</small>
            </div>
            <div className="split">
              <section className="stack">
                <div className="row">
                  <input
                    className="search"
                    aria-label="Search flow ID"
                    type="search"
                    placeholder="Search flow ID"
                    value={search}
                    onChange={(e) => find(e.target.value)}
                  />
                  <select
                    aria-label="Review status"
                    value={status}
                    onChange={(e) => filter(e.target.value)}
                  >
                    <option value="All">All statuses</option>
                    <option>Open</option>
                    <option>Closed</option>
                    {queue === queues[2] && <option>Unreviewed</option>}
                  </select>
                </div>
                {item ? (
                  <div className="flow-scroll">
                    <FlowTable
                      rows={rows}
                      selected={item.id}
                      onPick={pick}
                      heading={
                        queue === queues[0]
                          ? "Prediction"
                          : queue === queues[1]
                            ? "PCA error"
                            : "Decision"
                      }
                    />
                  </div>
                ) : (
                  <div role="status">
                    No matching flows.{" "}
                    <Button onClick={reset}>Clear filters</Button>
                  </div>
                )}
              </section>
              <section className="stack">
                {!item ? (
                  <p className="secondary">No flow selected</p>
                ) : (
                  <>
                    <div className="row spread">
                      <h2>
                        Flow <span className="accent">#{item.id}</span>
                      </h2>
                      <small>
                        {d.closed
                          ? "Closed · " + d.verdict
                          : item.decision === "Unflagged" && !draft
                            ? "Unreviewed"
                            : "Open"}
                      </small>
                    </div>
                    <code className="secondary">
                      192.0.2.{item.id - 1000}:51422 → 198.51.100.8:443 ·{" "}
                      {item.protocol}
                    </code>
                    <p>
                      {item.family
                        ? "Attack alert · Predicted family: " + item.family
                        : item.decision === "Unflagged"
                          ? "Unflagged · Available for manual investigation"
                          : "Anomaly review · Only PCA flagged this flow."}
                    </p>
                    <Evidence
                      rows={[
                        ["Attack probability", item.p.toFixed(4), "≥ 0.0180"],
                        ["PCA error", item.s.toFixed(4), "> 0.0700"],
                      ]}
                    />
                    <details key={item.id}>
                      <summary>Model details</summary>
                      <small>
                        ML 1.0.0 · Binary ≥ 0.0179929678 · PCA &gt;
                        0.0699615627527237
                      </small>
                    </details>
                    {item.decision === "Unflagged" && !draft ? (
                      <Button
                        onClick={() => {
                          pick(item.id);
                          filter("All");
                          update({ saved: true });
                        }}
                      >
                        Start investigation
                      </Button>
                    ) : (
                      <>
                        <label>
                          <strong>Investigation notes</strong>
                          <textarea
                            rows={3}
                            readOnly={d.closed}
                            value={d.text}
                            placeholder="What supports your decision?"
                            onChange={(e) => update({ text: e.target.value })}
                          />
                        </label>
                        {!d.closed && (
                          <>
                            <div className="row spread">
                              <Button
                                tone="primary"
                                disabled={!d.text.trim() || d.saved}
                                onClick={() => update({ saved: true })}
                              >
                                Save draft
                              </Button>
                              <select
                                aria-label="Verdict"
                                value={d.verdict}
                                onChange={(e) =>
                                  update({ verdict: e.target.value })
                                }
                              >
                                <option value="">Set verdict</option>
                                <option>Benign</option>
                                <option>Suspicious</option>
                                <option>Inconclusive</option>
                              </select>
                              {d.text.trim() && d.verdict && (
                                <Confirm
                                  title={"Close flow #" + item.id + "?"}
                                  onConfirm={() => {
                                    pick(item.id);
                                    filter("All");
                                    update({ closed: true, saved: true });
                                  }}
                                >
                                  <p>
                                    {d.verdict} · Closing makes the review
                                    read-only.
                                  </p>
                                </Confirm>
                              )}
                            </div>
                            <small role="status">
                              {d.saved
                                ? "Draft saved for this preview"
                                : draft
                                  ? "Unsaved changes"
                                  : "Assistance locked until verdict"}
                            </small>
                          </>
                        )}
                      </>
                    )}
                  </>
                )}
              </section>
            </div>
          </>
        ) : section === "Controls" ? (
          <div className="stack section">
            <h2>Actions</h2>
            <div className="row">
              <Button tone="primary" onClick={() => show("Investigation")}>
                Open example
              </Button>
              <Button onClick={() => show("States")}>View states</Button>
              <Button disabled>Run analysis</Button>
            </div>
            <h2>Input</h2>
            <label>
              Sample name <input defaultValue="Training session" />
            </label>
            <h2>Local retention</h2>
            <Notice>
              Keep metadata, 98 features and predictions until manual deletion.
              No CSV copy is retained.
            </Notice>
            <h2>Technical values</h2>
            <code>Flow #1047 · TCP · 10:34:55</code>
          </div>
        ) : (
          <div className="stack section">
            <h2>Importing</h2>
            <progress value={68} max={100} aria-label="Import progress" />
            <h2>Validation error</h2>
            <Notice error>
              Missing column “Flow Duration”. Check the CSV header before
              retrying.
            </Notice>
            <h2>Empty queue</h2>
            <Notice>No open alerts for this import.</Notice>
            <h2>Assistance unavailable</h2>
            <Notice>
              Local assistance is offline. Manual review remains available.
            </Notice>
          </div>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<Library />);
