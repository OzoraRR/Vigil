import { useState } from "react";
import { ModelIntelligence } from "./intelligence";
import { Evidence } from "./system";

export type Detection = {
  features: string[];
  units: Record<string, string>;
  pca_contributions: Record<string, number> | null;
  flow: Record<string, string | number | boolean | null> & {
    binary_probability: number;
    binary_threshold: number;
    binary_positive: boolean;
    anomaly_score: number;
    anomaly_threshold: number;
    anomaly_flag: boolean;
    family: string | null;
    confidence: number | null;
    reason: string;
    decision: string;
    version: string;
  };
};

const reasons: Record<string, string> = {
  BOTH_POSITIVE:
    "Both detectors flagged this flow. Their agreement triggered the alert without further family checks.",
  PCA_ONLY:
    "Only PCA flagged this flow. The binary score was below its cutoff, so the family classifier did not run. Check the unusual features against expected traffic.",
  FUSION_ACCEPTED:
    "The binary detector flagged this flow. The family rule accepted the alert even though PCA stayed within its cutoff.",
  FUSION_SUPPRESSED:
    "The binary detector flagged this flow, but the family rule did not pass and PCA stayed within its cutoff. The candidate family is shown only as evidence.",
  NEITHER:
    "Neither detector flagged this flow. You can still investigate it manually if the network context warrants review.",
};
const compact = (value: number) => Number(value.toPrecision(6)).toString();
function margin(score: number, threshold: number) {
  const delta = score - threshold;
  return (delta > 0 ? "+" : "") + compact(delta);
}
function display(value: Detection["flow"][string]) {
  return typeof value === "number"
    ? compact(value)
    : String(value ?? "Unavailable");
}
function Rule({ f }: { f: Detection["flow"] }) {
  if (!f.binary_positive || f.anomaly_flag || f.confidence === null)
    return null;
  const checks: [string, number, number][] = [
    ["Binary floor", f.binary_probability, Number(f.binary_floor)],
    ["Confidence floor", f.confidence, Number(f.confidence_floor)],
    ["PCA support", f.anomaly_score, Number(f.support_cutoff)],
    ["Binary fallback", f.binary_probability, Number(f.fallback_floor)],
  ];
  return (
    <>
      <p>Both floors must pass, plus either PCA support or binary fallback.</p>
      <dl>
        {checks.map(([name, value, threshold]) => (
          <div className="pair" key={name}>
            <dt>{name}</dt>
            <dd>
              ≥ {threshold} · {value >= threshold ? "Pass" : "Fail"}
            </dd>
          </div>
        ))}
      </dl>
    </>
  );
}

export function DetectionEvidence({
  data,
  title,
}: {
  data: Detection;
  title: string;
}) {
  const { flow: f, features, units, pca_contributions: parts } = data;
  const [term, search] = useState("");
  const matches = features.filter((k) =>
    k
      .replaceAll("_", " ")
      .includes(term.trim().toLowerCase().replaceAll("_", " ")),
  );
  const top = Object.entries(parts ?? {})
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5);
  const scores: [string, string, string][] = [
    [
      "Attack probability",
      f.binary_probability.toFixed(5),
      "≥ " + f.binary_threshold.toFixed(5),
    ],
    [
      "PCA error",
      f.anomaly_score.toFixed(5),
      "> " + f.anomaly_threshold.toFixed(5),
    ],
  ];
  if (f.binary_positive && f.confidence !== null)
    scores.push([
      "Family confidence",
      f.confidence.toFixed(5),
      f.anomaly_flag ? "Bypassed" : "≥ " + f.confidence_floor,
    ]);
  return (
    <>
      <div className="decision-summary">
        <h3>
          {title}
          {f.decision === "ATTACK_ALERT" && " · Predicted " + f.family}
        </h3>
        <p>{reasons[f.reason] ?? "Inspect the recorded model scores."}</p>
      </div>
      <Evidence rows={scores} />
      <details className="model-info">
        <summary>Model details</summary>
        <div className="stack">
          <small>
            Vigil ML {f.version} · {f.reason}
          </small>
          <dl>
            <dt>Binary margin</dt>
            <dd>{margin(f.binary_probability, f.binary_threshold)}</dd>
            <dt>PCA margin</dt>
            <dd>{margin(f.anomaly_score, f.anomaly_threshold)}</dd>
            {f.binary_positive && (
              <>
                <dt>Candidate family</dt>
                <dd>{f.family}</dd>
              </>
            )}
          </dl>
          <small>
            Margin is the score minus its cutoff before rounding. Equality
            triggers the binary gate. PCA requires a strictly higher score.
          </small>
          {f.binary_positive && (
            <small>
              Family confidence assumes an attack. It describes which family
              fits the flow.
            </small>
          )}
          <Rule f={f} />
          <div>
            <ModelIntelligence importVersion={f.version} />
          </div>
        </div>
      </details>
      <details className="feature-info">
        <summary>Feature evidence</summary>
        <div className="stack">
          <h3>Largest contributions to PCA error</h3>
          {top.length ? (
            <ol className="contributions">
              {top.map(([name, part]) => (
                <li className="row spread" key={name}>
                  <span>{name.replaceAll("_", " ")}</span>
                  <code>{compact(part)}</code>
                </li>
              ))}
            </ol>
          ) : (
            <small>Reconstruction breakdown unavailable for this import.</small>
          )}
          <small>
            Each value measures reconstruction error for one feature. It cannot
            establish the cause of the traffic.
          </small>
          <div className="row">
            <input
              className="search"
              type="search"
              aria-label="Find feature"
              placeholder="Find feature"
              value={term}
              onChange={(e) => search(e.target.value)}
            />
            <small role="status">
              {matches.length} of {features.length}
            </small>
          </div>
          {matches.length ? (
            <dl tabIndex={0} aria-label="Observed feature values">
              {matches.map((k) => (
                <div className="pair" key={k}>
                  <dt>{k.replaceAll("_", " ")}</dt>
                  <dd>
                    {display(f[k])}
                    {f[k] != null && <small> {units[k]}</small>}
                  </dd>
                </div>
              ))}
            </dl>
          ) : (
            <small>No matching features.</small>
          )}
        </div>
      </details>
    </>
  );
}
