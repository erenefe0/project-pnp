import React, { useState } from "react";
type Node = { id: string; kind: string; title: string };
export function Graph({
  items,
  edges,
}: {
  items: Node[];
  edges: { parent: string; child: string }[];
}) {
  const [focus, setFocus] = useState(""),
    [proofs, setProofs] = useState(false);
  const index = new Map(items.map((i) => [i.id, i]));
  const links = edges.filter(
    (e) =>
      !proofs ||
      ["formal_proof", "proof_candidate"].includes(
        index.get(e.child)?.kind ?? "",
      ),
  );
  const roots = [...new Set(links.map((e) => e.parent))];
  const root = roots.includes(focus) ? focus : roots[0];
  const children = links
    .filter((e) => e.parent === root)
    .map((e) => index.get(e.child)!);
  return (
    <section>
      <h2>Evidence dependencies</h2>
      <label>
        <input
          type="checkbox"
          checked={proofs}
          onChange={(e) => setProofs(e.target.checked)}
        />{" "}
        Proof records only
      </label>
      {roots.length > 0 && (
        <>
          <select
            aria-label="Statement"
            value={root}
            onChange={(e) => setFocus(e.target.value)}
          >
            {roots.map((id) => (
              <option key={id} value={id}>
                {index.get(id)?.title}
              </option>
            ))}
          </select>
          <svg
            role="img"
            aria-label="Dependencies of selected statement"
            viewBox={"0 0 600 " + (children.length * 55 + 20)}
          >
            {children.map((n, i) => (
              <g key={n.id}>
                <path
                  d={`M 140 ${children.length * 27} L 350 ${i * 55 + 25}`}
                  stroke="#647e88"
                />
                <circle cx="350" cy={i * 55 + 25} r="5" fill="#72cab1" />
                <text x="363" y={i * 55 + 30} fill="#dce5ea">
                  {n.kind.replaceAll("_", " ")}
                </text>
              </g>
            ))}
            <text x="16" y={children.length * 27 + 5} fill="#dce5ea">
              Statement
            </text>
            <circle cx="140" cy={children.length * 27} r="6" fill="#edcc78" />
          </svg>
          <p>{index.get(root)?.title}</p>
        </>
      )}
    </section>
  );
}
