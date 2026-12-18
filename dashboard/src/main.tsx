import { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
import { Graph } from "./Graph";
import { Benchmarks, type Sample } from "./Benchmarks";
import {
  Discovery,
  Summary,
  generatedEquations,
  type Attempt,
} from "./Discovery";
type Item = {
  id: string;
  kind: string;
  title: string;
  status: string;
  source: string;
  body: string;
};
type Session = {
  id: string;
  state: string;
  completed: number;
  config?: string;
};
const modes = {
  bounds: "Restricted circuit bounds",
  mixed: "Discovery and baselines",
  discover: "Generate new equations",
  stream: "Stream equivalence",
  baseline: "Baseline experiments",
};
type Data = {
  activity?: { id: number; agent: string; task: string; created: string }[];
  items: Item[];
  sessions: Session[];
  attempts: Attempt[];
  edges: { child: string; parent: string }[];
  metrics: { cpu: number; ram: number; gpu: string | null };
};

function App() {
  const [mode, setMode] = useState("bounds");
  const [selected, setSelected] = useState<string>();
  const [submitting, setSubmitting] = useState(false);
  const [connectionError, setConnectionError] = useState("");
  const latestRefresh = useRef(0);
  const [data, setData] = useState<Data>(),
    [error, setError] = useState(""),
    [filter, setFilter] = useState(""),
    [view, setView] = useState("Activity");
  async function refresh() {
    const request = ++latestRefresh.current;
    try {
      const r = await fetch("/api/state");
      if (!r.ok) throw Error(r.statusText);
      const next = await r.json();
      if (request === latestRefresh.current) {
        setData(next);
        setConnectionError("");
      }
    } catch (e) {
      if (request === latestRefresh.current) setConnectionError(String(e));
    }
  }
  useEffect(() => {
    let timer: number;
    let stopped = false;
    async function poll() {
      await refresh();
      if (!stopped) timer = window.setTimeout(poll, 2500);
    }
    poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, []);
  async function control(action: string, sid = "") {
    setSubmitting(true);
    try {
      const params = new URLSearchParams(
        action === "start" ? { mode } : { sid },
      );
      const r = await fetch("/api/control/" + action + "?" + params, {
        method: "POST",
        headers: { "X-PNP-Control": "1" },
      });
      if (!r.ok) throw Error(await r.text());
      setError("");
      await refresh();
    } catch (e) {
      setError(String(e));
    } finally {
      setSubmitting(false);
    }
  }
  const items = data?.items ?? [];
  const attempts = data?.attempts ?? [];
  const equations = useMemo(
    () => generatedEquations(data?.attempts ?? []),
    [data?.attempts],
  );
  const byId = useMemo(
    () => new Map(equations.map((e) => [e.id, e])),
    [equations],
  );
  const sessions = data?.sessions ?? [];
  const samples: Sample[] =
    view === "Benchmarks"
      ? JSON.parse(items.find((i) => i.kind === "benchmark")?.body ?? "[]")
      : [];

  function openDiscovery(id: string) {
    setSelected(id);
    setView("Discovery");
    window.scrollTo(0, 0);
  }

  function sessionRow(session: Session) {
    const { mode: sessionMode = "baseline", iterations } = JSON.parse(
      session.config ?? "{}",
    ) as { mode?: keyof typeof modes; iterations?: number };
    const running = session.state === "running";
    return (
      <article className="session" key={session.id}>
        <div>
          <b>{modes[sessionMode] ?? sessionMode}</b>
          <small>{session.id}</small>
        </div>
        <span>
          {session.completed}
          {iterations ? " / " + iterations : ""} attempts
        </span>
        <strong>{session.state}</strong>
        {!["completed", "exhausted"].includes(session.state) && (
          <button
            disabled={submitting}
            onClick={() => control(running ? "stop" : "resume", session.id)}
          >
            {running ? "Stop" : "Resume"}
          </button>
        )}
      </article>
    );
  }

  return (
    <>
      <header>
        <strong>Project PNP</strong>
        <span>Computational complexity laboratory</span>
        <a href="/api/report">Export report ↓</a>
      </header>
      <main>
        <h1>Research console</h1>
        <div className="metrics">
          {Object.entries(data?.metrics ?? {}).map(([k, v]) => (
            <div key={k}>
              <small>{k === "gpu" ? "GPU % / MiB" : k + " %"}</small>
              <b>{v ?? "Unavailable"}</b>
            </div>
          ))}
          <div>
            <small>Attempts</small>
            <b>{data?.attempts.length ?? 0}</b>
          </div>
        </div>
        <nav>
          {[
            "Activity",
            "Discovery",
            "Hypotheses",
            "Counterexamples",
            "Proofs",
            "Dependencies",
            "Benchmarks",
            "Library",
          ].map((s) => (
            <button
              key={s}
              aria-pressed={view === s}
              onClick={() => {
                setSelected(undefined);
                setView(s);
              }}
            >
              {s}
            </button>
          ))}
        </nav>
        {connectionError && (
          <p role="alert">Unable to refresh research data. {connectionError}</p>
        )}
        {error && <p role="alert">{error}</p>}
        {view === "Activity" ? (
          <section>
            <div className="controls">
              <label>
                Research mode
                <select
                  value={mode}
                  aria-describedby={
                    mode === "bounds" ? "bounds-help" : undefined
                  }
                  onChange={(event) => setMode(event.target.value)}
                >
                  {Object.entries(modes).map(([id, title]) => (
                    <option key={id} value={id}>
                      {title}
                    </option>
                  ))}
                </select>
              </label>
              <button
                className="start"
                disabled={submitting}
                onClick={() => control("start")}
              >
                Start research
              </button>
              {mode === "bounds" && (
                <small id="bounds-help">
                  Mine inequalities for monotone graph 2-CNF formulas. Test them
                  on additional graphs to find counterexamples.
                </small>
              )}
            </div>
            {sessions
              .filter(
                (s, i) =>
                  i === 0 || !["completed", "exhausted"].includes(s.state),
              )
              .map(sessionRow)}
            {sessions
              .slice(1)
              .some((s) => ["completed", "exhausted"].includes(s.state)) && (
              <details>
                <summary>Earlier completed sessions</summary>
                {sessions
                  .slice(1)
                  .filter((s) => ["completed", "exhausted"].includes(s.state))
                  .map(sessionRow)}
              </details>
            )}
            <h2>Agent activity</h2>
            {!data?.activity?.length && (
              <small>Agent events appear when research starts.</small>
            )}
            {data?.activity?.slice(0, 8).map((e) => (
              <article key={e.id}>
                <b>{e.agent}</b>
                <span>{e.task}</span>
                <small>{new Date(e.created).toLocaleTimeString()}</small>
              </article>
            ))}
            <h2>Research attempts</h2>
            {attempts.map((a) => {
              const eq = byId.get(a.id);
              return (
                <article className="attempt" key={a.id}>
                  {eq ? (
                    <button
                      className="inspect"
                      onClick={() => openDiscovery(a.id)}
                    >
                      <Summary equation={eq} compact />
                    </button>
                  ) : (
                    <code>{a.key}</code>
                  )}
                  <mark data-state={a.status}>{a.status}</mark>
                </article>
              );
            })}
          </section>
        ) : view === "Discovery" ? (
          <Discovery equations={equations} initialId={selected} />
        ) : view === "Dependencies" ? (
          <Graph items={items} edges={data?.edges ?? []} />
        ) : view === "Benchmarks" ? (
          <Benchmarks samples={samples} />
        ) : (
          <section>
            <input
              aria-label="Filter records"
              placeholder="Search records"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
            {items
              .filter(
                (i) =>
                  (view === "Library" ||
                    (view === "Proofs"
                      ? ["formal_proof", "proof_candidate"].includes(i.kind)
                      : i.kind ===
                        (view === "Hypotheses"
                          ? "conjecture"
                          : "counterexample"))) &&
                  (i.title + i.body)
                    .toLowerCase()
                    .includes(filter.toLowerCase()),
              )
              .map((i) => (
                <details key={i.id}>
                  <summary>
                    {i.title} <mark data-state={i.status}>{i.status}</mark>
                  </summary>
                  <pre>{JSON.stringify(JSON.parse(i.body), null, 2)}</pre>
                  <small>Source · {i.source}</small>
                </details>
              ))}
          </section>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
