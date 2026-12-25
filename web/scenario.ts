// Synthetic scenarios only. No inference or user flow ingestion.
export const queues = ["Attack alerts", "Anomaly review", "All flows"];
export const families = [
  "Botnet",
  "Reconnaissance",
  "DDoS",
  "DoS",
  "Web Attack",
  "Brute Force",
];
export const hours = Array.from(
  { length: 10 },
  (_, i) => String(i + 8).padStart(2, "0") + ":00",
);
export const blank = { text: "", verdict: "", closed: false, saved: false };
export const filters = {
  q: "",
  status: "All",
  family: "",
  proto: "",
  hour: "",
  decision: "",
  sort: "Newest",
  page: 0,
  id: 0,
};
export type Filters = typeof filters;
export type Review = typeof blank;
export type Batch = {
  id: number;
  name: string;
  date: string;
  count: number;
  error?: string;
  reviews: Record<number, Review>;
  views: Record<string, Filters>;
  queue: string;
};
export function batch(
  id: number,
  name: string,
  count: number,
  error?: string,
): Batch {
  return {
    id,
    name,
    count,
    error,
    date: new Date().toLocaleString("en-GB"),
    reviews: {},
    views: {},
    queue: queues[0],
  };
}
export function scenario(b: Batch) {
  return Array.from({ length: b.count }, (_, i) => {
    const id = 1047 + i;
    const seed = (i * 37 + b.id * 13) % 101;
    const hour = hours[Math.min(9, Math.floor((i * 10) / b.count))];
    const time =
      hour.slice(0, 3) +
      new Date(((i * 37) % 3600) * 1000).toISOString().slice(14, 19);
    const family =
      seed < [12, 22, 30, 15, 42, 68, 40, 15, 32, 9][hours.indexOf(hour)]
        ? families[seed % 6]
        : "";
    const flagged = family ? seed % 3 !== 0 : seed % 9 === 0;
    const p = family ? 0.92 + seed / 1000 : 0.002 + seed / 10000;
    const s = (flagged ? 0.082 : 0.006) + seed / 2000;
    const decision = family
      ? "Attack alert"
      : flagged
        ? "Anomaly review"
        : "Unflagged";
    const protocol = i % 5 === 0 ? "UDP" : "TCP";
    const src = "192.0.2." + ((i % 190) + 1),
      dst = "198.51.100." + (seed + 1);
    const sport = 51000 + i,
      port = protocol === "UDP" ? 53 : 443;
    return {
      id,
      time,
      hour,
      protocol,
      src,
      dst,
      sport,
      port,
      p,
      s,
      decision,
      family,
      flagged,
      packets: 10 + seed * 7,
      duration: 0.5 + (i % 8),
    };
  }).sort((a, b) => b.time.localeCompare(a.time));
}
export type Flow = ReturnType<typeof scenario>[number];
export function state(b: Batch, f: Flow) {
  const review = b.reviews[f.id];
  return review?.closed
    ? "Closed"
    : review || f.decision !== "Unflagged"
      ? "Open"
      : "Unreviewed";
}
