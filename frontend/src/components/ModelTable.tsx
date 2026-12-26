import { ModelInfo } from "../services/api";
import { pct } from "./ui";

const COLS = ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc", "fpr", "fnr"];

export default function ModelTable({ info }: { info?: ModelInfo }) {
  const t = info?.training;
  if (!t) return <p>No trained model installed.</p>;
  return (
    <>
      {t.smoke && <p className="error">These are synthetic test models. Their scores mean nothing.</p>}
      <div className="scroll"><table>
        <thead><tr><th>Model</th>{COLS.map((c) => <th key={c}>{c.toUpperCase()}</th>)}<th>ms</th></tr></thead>
        <tbody>{Object.entries(t.models).sort().map(([name, m]) => <tr key={name}>
          <td>{name}</td>{COLS.map((c) => <td key={c}>{pct(m[c])}</td>)}<td>{m.inference_ms?.toFixed(0) ?? "-"}</td></tr>)}</tbody>
      </table></div>
    </>
  );
}
