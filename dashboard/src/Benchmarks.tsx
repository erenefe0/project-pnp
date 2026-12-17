import { useState } from "react";

export type Sample = {
  n: number;
  ns: number;
  solver: string;
  family: string;
  python_peak_bytes: number;
};
const colors = ["#70d7bc", "#efbd76", "#8eb7fb", "#d29cdd"];
function median(values: number[]) {
  const sorted = [...values].sort((a, b) => a - b);
  const center = Math.floor(sorted.length / 2);
  return sorted.length % 2
    ? sorted[center]
    : (sorted[center - 1] + sorted[center]) / 2;
}

export function Benchmarks({ samples }: { samples: Sample[] }) {
  const [family, setFamily] = useState("random");
  const [measure, setMeasure] = useState<"ns" | "python_peak_bytes">("ns");
  const rows = samples.filter((s) => s.family === family);
  const sizes = [...new Set(rows.map((s) => s.n))].sort((a, b) => a - b);
  const methods = [...new Set(rows.map((s) => s.solver))];
  const divisor = measure === "ns" ? 1000 : 1024;
  const unit = measure === "ns" ? "μs" : "KiB";
  const series = methods.map((method) =>
    sizes.map((n) => {
      const matching = rows.filter((s) => s.n === n && s.solver === method);
      return {
        n,
        value: matching.length
          ? median(matching.map((s) => s[measure])) / divisor
          : 0,
      };
    }),
  );
  const peak = Math.max(
    1,
    ...series.flatMap((points) => points.map((p) => p.value)),
  );
  const x = (n: number) =>
    sizes.length === 1
      ? 330
      : 72 + (520 * (n - sizes[0])) / (sizes[sizes.length - 1] - sizes[0]);
  const y = (value: number) => 205 - (165 * value) / peak;
  return (
    <section>
      <h2>Measured growth</h2>
      <div className="selectors">
        <label>
          Instance family
          <select value={family} onChange={(e) => setFamily(e.target.value)}>
            {["random", "planted", "tseitin", "pigeonhole"].map((f) => (
              <option key={f}>{f}</option>
            ))}
          </select>
        </label>
        <label>
          Measurement
          <select
            value={measure}
            onChange={(e) => setMeasure(e.target.value as typeof measure)}
          >
            <option value="ns">Runtime</option>
            <option value="python_peak_bytes">Python allocations</option>
          </select>
        </label>
      </div>
      {rows.length === 0 ? (
        <p>
          Run <code>pnp benchmark run</code> to collect measurements.
        </p>
      ) : (
        <>
          <svg
            viewBox="0 0 650 260"
            role="img"
            aria-label={family + " empirical growth chart in " + unit}
          >
            {[0, 0.5, 1].map((frac) => (
              <g key={frac}>
                <line
                  x1="66"
                  x2="600"
                  y1={y(frac * peak)}
                  y2={y(frac * peak)}
                  stroke="#36434e"
                />
                <text x="60" y={y(frac * peak) + 4} textAnchor="end">
                  {(frac * peak).toFixed(1)}
                </text>
              </g>
            ))}
            {sizes.map((n) => (
              <text key={n} x={x(n)} y="227" textAnchor="middle">
                {n}
              </text>
            ))}
            <text x="330" y="250" textAnchor="middle">
              Variables
            </text>
            <text x="18" y="23">
              {unit}
            </text>
            {series.map((points, i) => (
              <g key={methods[i]}>
                <polyline
                  points={points
                    .map((p) => x(p.n) + "," + y(p.value))
                    .join(" ")}
                  fill="none"
                  stroke={colors[i]}
                  strokeWidth="2.5"
                />
                {points.map((p) => (
                  <circle
                    key={p.n}
                    cx={x(p.n)}
                    cy={y(p.value)}
                    r="4"
                    fill={colors[i]}
                  >
                    <title>
                      {methods[i]} · {p.n} variables · {p.value.toFixed(2)}{" "}
                      {unit}
                    </title>
                  </circle>
                ))}
              </g>
            ))}
          </svg>
          <div className="legend">
            {methods.map((m, i) => (
              <span key={m} style={{ color: colors[i] }}>
                {m}
              </span>
            ))}
          </div>
          <table>
            <caption>Median measurement by variable count ({unit})</caption>
            <thead>
              <tr>
                <th>Solver</th>
                {sizes.map((n) => (
                  <th key={n}>n = {n}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {series.map((points, i) => (
                <tr key={methods[i]}>
                  <td>{methods[i]}</td>
                  {points.map((p) => (
                    <td key={p.n}>{p.value.toFixed(2)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  );
}
