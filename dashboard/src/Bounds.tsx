import { Fragment } from "react";

type Sample = {
  graph?: string;
  n: number;
  edges: [number, number][];
  features: Record<string, number>;
  lhs: number;
  rhs: number;
};

export type BoundData = {
  discovery?: {
    method: string;
    statement: string;
    seed: number;
    training_graphs: number;
    reused_witnesses: number;
    tight_graphs: number;
    screened: number;
    eligible: number;
  };
  tested_graphs?: number;
  violations?: number;
  tight_examples?: number;
  by_size?: Record<string, { tested: number; violations: number }>;
  counterexample?: Sample;
  example?: Sample;
  definitions?: Record<string, string>;
  reasoning?: string;
};

function Diagram({ sample }: { sample: Sample }) {
  const { n, edges } = sample;
  if (n < 1 || n > 16) return null;
  const points = Array.from({ length: n }, (_, i) => {
    const angle = (2 * Math.PI * i) / n;
    const radius = n === 1 ? 0 : 77;
    return {
      x: 100 + radius * Math.sin(angle),
      y: 100 - radius * Math.cos(angle),
    };
  });
  return (
    <svg viewBox="0 0 200 200" aria-hidden="true">
      {edges.map(([u, v]) => (
        <line
          key={`${u}-${v}`}
          x1={points[u].x}
          y1={points[u].y}
          x2={points[v].x}
          y2={points[v].y}
          stroke="#769fb5"
          strokeWidth="1.5"
        />
      ))}
      {points.map(({ x, y }, i) => (
        <g key={i}>
          <circle cx={x} cy={y} r="12" fill="#214c44" stroke="#90e6ce" />
          <text x={x} y={y} dy=".35em" textAnchor="middle">
            {i}
          </text>
        </g>
      ))}
    </svg>
  );
}

function Example({
  sample,
  witness = false,
}: {
  sample: Sample;
  witness?: boolean;
}) {
  const { n, edges, features, lhs, rhs } = sample;
  return (
    <div className="bound-example">
      <Diagram sample={sample} />
      <div>
        <h3>
          {witness
            ? "Counterexample"
            : lhs === rhs
              ? "Tight example"
              : "Example graph"}
        </h3>
        <strong className={witness ? "violation" : undefined}>
          Left side {lhs} {lhs === rhs ? "=" : lhs > rhs ? ">" : "<"} right side{" "}
          {rhs}
        </strong>
        <div className="witness-inputs">
          {Object.entries(features).map(([name, value]) => (
            <code
              className={
                ["D", "W", "B", "P", "L"].includes(name) ? "circuit-metric" : undefined
              }
              key={name}
            >
              {name} = {value}
            </code>
          ))}
        </div>
        <small>
          {n} vertices · {edges.length} edges
        </small>
        <code>{edges.map(([u, v]) => `(${u}, ${v})`).join(", ") || "∅"}</code>
      </div>
    </div>
  );
}

export function BoundChecks({ data }: { data: BoundData }) {
  const { discovery, counterexample, example } = data;
  const definitions = {
    D: "Minimum number of terms in a DNF for F.",
    W: "Minimum number of distinct residual functions at a balanced prefix, including constants.",
    B: "Minimum total number of distinct residual states in a layered ordered branching program.",
    ...data.definitions,
  };
  return (
    <>
      <div className="evidence-grid">
        {discovery && (
          <div>
            <h3>Hypothesis generation</h3>
            <dl>
              <dt>Seed</dt>
              <dd>{discovery.seed}</dd>
              <dt>Training graphs</dt>
              <dd>{discovery.training_graphs}</dd>
              <dt>Reused counterexamples</dt>
              <dd>{discovery.reused_witnesses}</dd>
              <dt>Equality on training graphs</dt>
              <dd>{discovery.tight_graphs}</dd>
              <dt>Eligible inequalities</dt>
              <dd>
                {discovery.eligible} of {discovery.screened}
              </dd>
            </dl>
          </div>
        )}
        <div>
          <h3>Finite graph checks</h3>
          {data.tested_graphs == null ? (
            <small>Awaiting check results</small>
          ) : (
            <dl>
              <dt>Graphs beyond training</dt>
              <dd>{data.tested_graphs}</dd>
              <dt>Violations</dt>
              <dd>{data.violations}</dd>
              <dt>Equality cases</dt>
              <dd>{data.tight_examples}</dd>
            </dl>
          )}
          {counterexample ? (
            <p>A single violating graph refutes the proposed inequality.</p>
          ) : (
            <p>
              Finite checks cannot prove this inequality for all graphs or
              establish a general circuit lower bound.
            </p>
          )}
        </div>
      </div>
      {counterexample && <Example sample={counterexample} witness />}
      {example &&
        (!example.graph || example.graph !== counterexample?.graph) &&
        (counterexample ? (
          <details>
            <summary>Comparison graph</summary>
            <Example sample={example} />
          </details>
        ) : (
          <Example sample={example} />
        ))}
      {data.reasoning && <p>{data.reasoning}</p>}
      {data.by_size && (
        <details>
          <summary>Checks by graph size</summary>
          <table>
            <thead>
              <tr>
                <th>Vertices</th>
                <th>Graphs tested</th>
                <th>Violations</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.by_size).map(([size, stats]) => (
                <tr key={size}>
                  <th scope="row">{size}</th>
                  <td>{stats.tested}</td>
                  <td>{stats.violations}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
      <details>
        <summary>Formula and complexity measures</summary>
        <p>
          Each edge (i, j) gives a clause (xᵢ ∨ xⱼ). F is the conjunction of
          these clauses.
        </p>
        <dl className="measures">
          {Object.entries(definitions).map(([symbol, definition]) => (
            <Fragment key={symbol}>
              <dt>
                <code>{symbol}</code>
              </dt>
              <dd>{definition}</dd>
            </Fragment>
          ))}
        </dl>
      </details>
    </>
  );
}
