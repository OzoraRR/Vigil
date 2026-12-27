import { useRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import "./system.css";

export function Button({
  tone = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  tone?: "primary" | "quiet" | "";
}) {
  return <button type="button" className={tone} {...props} />;
}

export function Choices({
  label,
  items,
  counts,
  value,
  onChange,
}: {
  label: string;
  items: readonly string[];
  counts?: string[];
  value: string;
  onChange: (name: string) => void;
}) {
  return (
    <div role="group" aria-label={label} className="row choices">
      {items.map((item, index) => (
        <button
          key={item}
          type="button"
          aria-pressed={item === value}
          aria-description={counts ? counts[index] + " flows" : undefined}
          onClick={() => onChange(item)}
        >
          {item}
          {counts && (
            <span className="number" aria-hidden="true">
              {counts[index]}
            </span>
          )}
        </button>
      ))}
    </div>
  );
}

export function Notice({
  children,
  error = false,
}: {
  children: ReactNode;
  error?: boolean;
}) {
  return (
    <div
      className="notice"
      tabIndex={error ? -1 : undefined}
      role={error ? "alert" : "status"}
    >
      {children}
    </div>
  );
}

export function Confirm({
  title,
  children,
  onConfirm,
}: {
  title: string;
  children: ReactNode;
  onConfirm: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  return (
    <>
      <Button aria-haspopup="dialog" onClick={() => ref.current?.showModal()}>
        Close review…
      </Button>
      <dialog ref={ref} aria-label={title}>
        <form method="dialog" className="stack">
          <h2>{title}</h2>
          {children}
          <div className="row spread">
            <button value="cancel">Cancel</button>
            <button
              value="close"
              onClick={() => {
                ref.current?.close();
                onConfirm();
              }}
            >
              Confirm closure
            </button>
          </div>
        </form>
      </dialog>
    </>
  );
}

export type FlowRow = {
  id: number;
  time: string;
  summary: string;
  protocol: string;
  status?: string;
  evidence?: string;
};
export function FlowTable({
  rows,
  heading,
  selected,
  onPick,
}: {
  rows: FlowRow[];
  heading: string;
  selected?: number;
  onPick: (id: number, keyboard: boolean) => void;
}) {
  const hasStatus = rows.some((r) => r.status);
  return (
    <table className="queue" aria-label="Flow queue">
      <thead>
        <tr>
          {[
            "Flow",
            "Time",
            heading,
            "Protocol",
            ...(hasStatus ? ["Status"] : []),
          ].map((k) => (
            <th key={k} scope="col">
              {k}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr
            key={row.id}
            className={row.id === selected ? "current" : ""}
            onClick={(event) => onPick(row.id, event.detail === 0)}
          >
            <td>
              <button
                type="button"
                aria-pressed={row.id === selected}
                aria-description={
                  row.status
                    ? [row.summary, row.time, row.protocol, row.status].join(
                        ", ",
                      )
                    : undefined
                }
              >
                #{row.id}
              </button>
            </td>
            <td>{row.time}</td>
            <td>
              {row.summary}
              {row.evidence && <small>{row.evidence}</small>}
            </td>
            <td>{row.protocol}</td>
            {hasStatus && <td>{row.status}</td>}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function Evidence({ rows }: { rows: [string, string, string][] }) {
  return (
    <table className="evidence" aria-label="Detection evidence">
      <thead>
        <tr>
          <th>Evidence</th>
          <th>Observed</th>
          <th>Threshold</th>
        </tr>
      </thead>
      <tbody>
        {rows.map(([name, value, cutoff]) => (
          <tr key={name}>
            <td>{name}</td>
            <td>{value}</td>
            <td>{cutoff}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
