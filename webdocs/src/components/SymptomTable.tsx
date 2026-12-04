import type { ReactNode } from "react";

export type SymptomRow = {
  symptom: string;
  cause: ReactNode;
  fix: ReactNode;
};

export default function SymptomTable({ rows }: { rows: SymptomRow[] }) {
  return (
    <div className="doc-table-wrap">
      <table className="doc-table">
        <thead>
          <tr>
            <th className="w-[26%]">Symptom</th>
            <th className="w-[37%]">Likely cause</th>
            <th className="w-[37%]">Fix</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.symptom}>
              <td className="font-medium text-amber">{r.symptom}</td>
              <td>{r.cause}</td>
              <td>{r.fix}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
