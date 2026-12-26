import { useRef, useState } from "react";
import { Button, Choices } from "./system";
import report from "../docs/evaluation_results.json";

const version = "1.0.0";
const percent = (value: number) => (value * 100).toFixed(4) + "%";
const count = (n: number) => n.toLocaleString("en-US");
const sections = ["Performance", "Families", "Decision rules"];
type Results = typeof report.test;

function Performance({ results: r }: { results: Results }) {
  const rows = [
    ["Precision", percent(r.alerts.precision), percent(r.queue.precision)],
    ["Recall", percent(r.alerts.recall), percent(r.queue.recall)],
    ["False positive rate", percent(r.alerts.fpr), percent(r.queue.fpr)],
    ["F1", percent(r.alerts.f1), percent(r.queue.f1)],
    ["Benign flows flagged", count(r.alerts.fp), count(r.queue.fp)],
    ["Missed attacks", count(r.alerts.fn), count(r.queue.fn)],
  ];
  return (
    <>
      <table aria-label="Offline detection results">
        <thead>
          <tr>
            <th scope="col">Metric</th>
            <th scope="col">Alerts only</th>
            <th scope="col">Alerts + reviews</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([label, a, b]) => (
            <tr key={label}>
              <th scope="row">{label}</th>
              <td data-label="Alerts only">{a}</td>
              <td data-label="Alerts + reviews">{b}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="stack impact">
        <h3>What anomaly review adds</h3>
        <p>
          The PCA-only queue caught{" "}
          <strong>{count(r.fusion.recovered)} additional attacks</strong> and
          added <strong>{count(r.fusion.review_fp)} benign flows</strong> for
          review. Each flow counts once.
        </p>
        <small>
          Precision measures the share of flagged flows that were attacks.
          Recall measures the share of attacks caught. False positive rate uses
          all benign flows as its denominator.
        </small>
      </div>
    </>
  );
}

function Families({ results: r }: { results: Results }) {
  const family = r.final_family;
  return (
    <>
      <div className="row spread">
        <h3>Final attack predictions</h3>
        <code>Macro F1 {percent(family.macro_f1)}</code>
      </div>
      <table aria-label="Final family performance">
        <thead>
          <tr>
            {["Family", "Attacks", "Precision", "Recall"].map((label) => (
              <th key={label} scope="col">
                {label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Object.entries(family.per_family).map(([name, v]) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              <td data-label="Attacks">{count(v.support)}</td>
              <td data-label="Precision">{(100 * v.precision).toFixed(2)}%</td>
              <td data-label="Recall">{(100 * v.recall).toFixed(2)}%</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Fusion suppressed {count(r.fusion.lost)} true attacks that passed the
        binary gate.
      </p>
      <small>
        The attack count comes from the dataset labels. Macro F1 gives each
        family equal weight. Results include gating and fusion errors.
      </small>
      <p>
        Botnet alerts included {count(r.fusion.bot_benign)} benign flows. Check
        endpoint behavior before assigning a verdict.
      </p>
    </>
  );
}

function Rules() {
  return (
    <div className="stack rules">
      <div>
        <h3>Binary classifier · 40 features</h3>
        <p>
          Histogram gradient boosting estimates attack probability. Reaching the
          cutoff activates family classification.
        </p>
      </div>
      <div>
        <h3>Family classifier · 24 features</h3>
        <p>
          Calibrated Extra Trees ranks six families for binary positives.
          Confidence assumes an attack and describes the predicted family.
        </p>
      </div>
      <div>
        <h3>Independent PCA · 60 features</h3>
        <p>
          Every flow is compared with patterns learned from benign traffic using
          32 components. A reconstruction error above the cutoff flags a
          deviation. A large feature contribution alone cannot identify its
          cause.
        </p>
      </div>
      <div>
        <h3>Decision fusion</h3>
        <p>
          When both branches flag a flow, Vigil issues an alert. Binary-only
          positives must pass the family rule. PCA-only positives enter review
          without a family. All remaining flows stay available for manual
          investigation.
        </p>
      </div>
    </div>
  );
}

export function ModelIntelligence({
  importVersion,
}: {
  importVersion?: string;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [section, setSection] = useState(sections[0]);
  const [split, setSplit] = useState("Test");
  const results = split === "Test" ? report.test : report.validation;
  return (
    <>
      <Button
        className="quiet model-trigger"
        aria-haspopup="dialog"
        onClick={() => dialog.current?.showModal()}
      >
        Model intelligence
      </Button>
      <dialog
        className="intelligence"
        ref={dialog}
        aria-label="Model intelligence"
      >
        <header className="row spread bar">
          <h2>Vigil ML {version}</h2>
          <Button tone="quiet" onClick={() => dialog.current?.close()}>
            Close
          </Button>
        </header>
        <div className="stack benchmark">
          <small>
            CICIDS-2017 · Frozen offline evaluation. The active import is not
            scored against labels here.
          </small>
          {importVersion && importVersion !== version && (
            <p>Import version {importVersion} differs from this benchmark.</p>
          )}
          <Choices
            items={sections}
            label="Model information"
            value={section}
            onChange={setSection}
          />
          {section === sections[2] ? (
            <Rules />
          ) : (
            <>
              <div className="row spread">
                <select
                  aria-label="Evaluation split"
                  value={split}
                  onChange={(e) => setSplit(e.target.value)}
                >
                  <option value="Test">Held-out test</option>
                  <option value="Validation">Validation</option>
                </select>
                <small role="status">
                  {count(results.flows)} flows · {count(results.attacks)}{" "}
                  attacks
                </small>
              </div>
              {section === sections[0] ? (
                <Performance results={results} />
              ) : (
                <Families results={results} />
              )}
            </>
          )}
          <small className="limits">
            Sessions were grouped within the same capture week. Validation
            informed model selection. Performance on new networks and unseen
            attacks remains unverified.
          </small>
        </div>
      </dialog>
    </>
  );
}
