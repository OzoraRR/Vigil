import { useEffect, useState } from "react";
import { Button, Notice } from "./system";
import columns from "./columns.json";

type FileInfo = { name: string; count: number; error?: string };
export function Wizard({
  finish,
  cancel,
}: {
  finish: (info: FileInfo) => void;
  cancel: () => void;
}) {
  const [step, set] = useState(0);
  const [info, choose] = useState<FileInfo>({ name: "", count: 0 });
  const [busy, wait] = useState(false);
  function select(data: FileInfo) {
    choose(data);
    set(1);
  }
  async function inspect(file: File) {
    wait(true);
    try {
      if (!/\.csv$/i.test(file.name) || file.size > 2000000)
        throw Error("Choose a CSV up to 2 MB for this preview.");
      const [header, ...lines] = (await file.text()).trim().split(/\r?\n/);
      const names = header
        .split(",")
        .map((v) => v.trim().replace(/^"|"$/g, "").trim());
      const missing = columns.filter(
        (n) => names.filter((k) => k === n).length !== 1,
      );
      if (missing.length)
        throw Error("Missing or ambiguous columns: " + missing.join(", "));
      if (!lines.length || lines.length > 1000)
        throw Error("Use 1–1,000 data rows in this demo.");
      const index = (k: string) => names.indexOf(k);
      lines.forEach((line, i) => {
        const cells = line
          .split(",")
          .map((v) => v.trim().replace(/^"|"$/g, "").trim());
        const [d, f, b] = [
          "Flow Duration",
          "Total Fwd Packets",
          "Total Backward Packets",
        ].map((k) => Number(cells[index(k)] || NaN));
        if (
          cells.length !== names.length ||
          !Number.isFinite(d) ||
          d < 0 ||
          ![f, b].every((v) => Number.isSafeInteger(v) && v >= 0) ||
          f + b === 0
        )
          throw Error(
            "Check duration, packet counts or field count at row " +
              (i + 2) +
              ".",
          );
      });
      select({ name: file.name, count: lines.length });
    } catch (e) {
      select({ name: file.name, count: 0, error: String(e) });
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    if (step !== 3) return;
    const timer = setTimeout(() => finish(info), 1200);
    return () => clearTimeout(timer);
  }, [step, info, finish]);
  return (
    <section className="wizard stack section">
      <div className="row spread">
        <h1>Import CSV</h1>
        <Button tone="quiet" onClick={cancel}>
          Cancel
        </Button>
      </div>
      <div className="row bar">
        {["Upload", "Validate", "Review", "Analyze"].map((s, i) => (
          <p key={s} className={i === step ? "accent" : "secondary"}>
            {i + 1} · {s}
          </p>
        ))}
      </div>
      {!step ? (
        <>
          <h2>Choose a sample</h2>
          <Notice>
            Simulation only. The file stays local. The preview checks headers
            and core counts, then generates synthetic flows matching the row
            count. No ML inference.
          </Notice>
          <div className="row">
            <Button
              tone="primary"
              disabled={busy}
              onClick={() => select({ name: "Friday.csv", count: 180 })}
            >
              Use synthetic sample
            </Button>
            <Button
              disabled={busy}
              onClick={() =>
                select({
                  name: "Incomplete.csv",
                  count: 0,
                  error:
                    "Missing Flow Duration at row 12. Supply microseconds and retry.",
                })
              }
            >
              Try invalid sample
            </Button>
          </div>
          <label>
            Or select a test CSV{" "}
            <input
              type="file"
              accept=".csv"
              disabled={busy}
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) void inspect(f);
              }}
            />
          </label>
          <small>
            Simple comma-separated records only · 2 MB · 1,000 rows maximum · No
            embedded commas or multiline fields
          </small>
          <details>
            <summary>Required columns ({columns.length})</summary>
            {columns.join(" · ")}
          </details>
        </>
      ) : (
        <>
          <h2>{info.name}</h2>
          {info.error ? (
            <>
              <Notice error>{info.error}</Notice>
              <div className="row">
                <Button onClick={() => set(0)}>Choose another file</Button>
                <Button onClick={() => finish(info)}>
                  Record failed import
                </Button>
              </div>
            </>
          ) : step === 3 ? (
            <>
              <progress aria-label="Simulating analysis" />
              <p role="status">Generating synthetic results…</p>
            </>
          ) : (
            <>
              <dl>
                <dt>Records</dt>
                <dd>{info.count}</dd>
                <dt>Required fields</dt>
                <dd>
                  {columns.length} / {columns.length}
                </dd>
                <dt>Duration unit</dt>
                <dd>Microseconds</dd>
              </dl>
              {step === 2 && (
                <>
                  <p>Independent review · ML 1.0.0 simulation</p>
                  <Notice>
                    Only preview metadata, filters and notes remain in this
                    browser tab. No CSV copy is saved.
                  </Notice>
                </>
              )}
              <div className="row spread">
                <Button onClick={() => set(step - 1)}>Back</Button>
                <Button tone="primary" onClick={() => set(step + 1)}>
                  {step === 1 ? "Review import" : "Run simulation"}
                </Button>
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
