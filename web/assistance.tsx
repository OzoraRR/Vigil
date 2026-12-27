import { useLayoutEffect, useEffect, useRef, useState } from "react";
import { Button, Notice } from "./system";

const windows = { w60: "1 min", w300: "5 min", w900: "15 min" };
const metrics = {
  exact: "Exact matches",
  src: "Same source",
  dst: "Same destination",
  unique: "Unique flows",
};
type Span = keyof typeof windows;
type Metric = keyof typeof metrics;
type Evidence = Record<Span, Record<Metric, number> & { partial: boolean }> & {
  packets: { observed: number; benign_p95: number };
  benign_median: number;
};
type Analysis = {
  batch: number;
  flow: number;
  revision: number;
  mode: "validated_selection" | "backend_only";
  reasons: string[];
  hypothesis: string | null;
  missing: string;
  check: string | null;
  sources: string[];
  evidence: Evidence;
};
const spans = Object.keys(windows) as Span[];
const fields = Object.keys(metrics) as Metric[];
const number = new Intl.NumberFormat("en-US");

function count(n: number, unit: string) {
  return number.format(n) + " " + unit + (n === 1 ? "" : "s");
}

function reference(key: string, e: Evidence) {
  if (key === "packets.observed")
    return ["Selected flow", count(e.packets.observed, "packet")];
  if (key === "packets.benign_p95")
    return ["Benign P95", count(e.packets.benign_p95, "packet")];
  const [window, field, extra] = key.split(".");
  if (extra !== undefined) throw Error("Invalid evidence.");
  const span = spans.find((s) => s === window);
  if (!span) throw Error("Invalid evidence.");
  if (field === "partial" && e[span].partial)
    return ["History · " + windows[span], "Incomplete"];
  const metric = fields.find((m) => m === field);
  if (!metric) throw Error("Invalid evidence.");
  return [
    metrics[metric] + " · " + windows[span],
    count(e[span][metric], "flow"),
  ];
}

function fallback(reasons: string[]) {
  switch (reasons.at(-1)) {
    case "no_match":
      return "No supported hypothesis for this evidence. Review the measurements manually.";
    case "offline":
      return "Local AI is offline.";
    case "busy":
      return "Local AI is busy with another case.";
    case "runtime":
      return "Local AI did not return a complete response.";
    default:
      return "The suggested analysis did not pass validation.";
  }
}

function Findings({ result }: { result: Analysis }) {
  const e = result.evidence;
  const incomplete = spans.filter((s) => e[s].partial).map((s) => windows[s]);
  const lead = result.mode === "validated_selection";
  return (
    <div className="stack ai-findings">
      {!lead && <p>{fallback(result.reasons)}</p>}
      {incomplete.length > 0 && (
        <strong>Incomplete history · {incomplete.join(", ")}</strong>
      )}
      {lead ? (
        <>
          <div>
            <h3>Hypothesis</h3>
            <p>{result.hypothesis}</p>
          </div>
          <div>
            <h3>Missing evidence</h3>
            <p>
              {result.missing.replace(
                /^Incomplete history: w\d+(?:, w\d+)*\. /,
                "",
              )}
            </p>
          </div>
          <div>
            <h3>Recommended check</h3>
            <p>{result.check}</p>
          </div>
          <div>
            <h3>Supporting evidence</h3>
            <dl>
              {result.sources.map((key) => {
                const [name, value] = reference(key, e);
                return (
                  <div key={key}>
                    <dt>{name}</dt>
                    <dd>{value}</dd>
                  </div>
                );
              })}
            </dl>
          </div>
        </>
      ) : (
        <>
          <div>
            <h3>Selected flow</h3>
            <p>
              {count(e.packets.observed, "packet")} · Benign median{" "}
              {number.format(e.benign_median)} · P95{" "}
              {number.format(e.packets.benign_p95)}
            </p>
          </div>
          <table>
            <caption>Related flows</caption>
            <thead>
              <tr>
                <th scope="col">Match</th>
                {spans.map((s) => (
                  <th scope="col" key={s}>
                    {windows[s]}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {fields.map((m) => (
                <tr key={m}>
                  <th scope="row">{metrics[m]}</th>
                  {spans.map((s) => (
                    <td key={s}>
                      <span aria-hidden="true" className="ai-time">
                        {windows[s]}
                      </span>
                      {number.format(e[s][m])}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <small>
            Counts overlap. Unique flows count each related flow once per
            window.
          </small>
        </>
      )}
    </div>
  );
}

export function Assistance({
  batch,
  flow,
  revision,
  load,
}: {
  batch: number;
  flow: number;
  revision: number;
  load: (signal: AbortSignal) => Promise<Analysis>;
}) {
  const [result, setResult] = useState<Analysis>();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const current = useRef<AbortController | null>(null);
  const content = useRef<HTMLDivElement>(null);
  const status = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    const el = content.current;
    if (
      !(result || error) ||
      !el?.contains(document.activeElement) ||
      !el.closest("details")?.open
    )
      return;
    const rect = el.getBoundingClientRect();
    if (rect.top >= 0 && rect.top < innerHeight && rect.bottom > innerHeight)
      el.scrollIntoView({
        block: rect.height > innerHeight ? "start" : "nearest",
        behavior: "instant",
      });
  }, [result, error]);
  useEffect(
    () => () => {
      current.current?.abort();
      current.current = null;
    },
    [],
  );
  async function analyze() {
    if (current.current) return;
    const controller = new AbortController();
    current.current = controller;
    const timer = window.setTimeout(() => controller.abort(), 50000);
    setPending(true);
    setResult(undefined);
    setError("");
    try {
      const data = await load(controller.signal);
      if (current.current !== controller) return;
      if (
        data.batch !== batch ||
        data.flow !== flow ||
        data.revision !== revision
      )
        throw Error("Review changed. Reopen the flow.");
      const e = data.evidence;
      if (
        !spans.every(
          (s) =>
            typeof e[s].partial === "boolean" &&
            fields.every((k) => Number.isSafeInteger(e[s][k]) && e[s][k] >= 0),
        ) ||
        ![e.packets.observed, e.packets.benign_p95, e.benign_median].every(
          Number.isFinite,
        ) ||
        !Array.isArray(data.reasons)
      )
        throw Error("Invalid evidence.");
      if (data.mode === "validated_selection") {
        if (
          ![data.hypothesis, data.check, data.missing].every(
            (v) => typeof v === "string" && v.trim(),
          ) ||
          !Array.isArray(data.sources) ||
          !data.sources.length
        )
          throw Error("Incomplete analysis.");
        data.sources.forEach((key) => reference(key, e));
      } else if (data.mode !== "backend_only") throw Error("Unknown response.");
      if (
        data.reasons.at(-1) === "no_match" &&
        content.current?.contains(document.activeElement)
      )
        status.current?.focus({ preventScroll: true });
      setResult(data);
    } catch (exc) {
      if (current.current === controller)
        setError(
          controller.signal.aborted
            ? "Analysis timed out."
            : exc instanceof Error && !(exc instanceof TypeError) && exc.message
              ? exc.message
              : "Analysis unavailable. Check the local service.",
        );
    } finally {
      window.clearTimeout(timer);
      if (current.current === controller) {
        current.current = null;
        setPending(false);
      }
    }
  }
  const lead = result?.mode === "validated_selection";
  return (
    <details className="ai-panel">
      <summary>AI assistance</summary>
      <div className="stack" ref={content}>
        <div className="row spread">
          {result?.reasons.at(-1) !== "no_match" && (
            <Button
              tone={result ? "quiet" : "primary"}
              onClick={analyze}
              aria-disabled={pending}
            >
              {pending
                ? "Analyzing…"
                : lead
                  ? "Generate again"
                  : result || error
                    ? "Try again"
                    : "Generate analysis"}
            </Button>
          )}
          <small role="status" tabIndex={-1} ref={status}>
            {pending
              ? "Running locally…"
              : lead
                ? "Local AI · Validated selection"
                : result
                  ? "Measured facts only"
                  : error
                    ? ""
                    : "Local · Not saved"}
          </small>
        </div>
        {error && <Notice error>{error}</Notice>}
        {result && <Findings result={result} />}
      </div>
    </details>
  );
}
