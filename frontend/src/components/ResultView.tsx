import { useState } from "react";
import { api, Result } from "../services/api";
import { Bars, Card, pct } from "./ui";

export default function ResultView({ result, readOnly = false }: { result: Result; readOnly?: boolean }) {
  const [note, setNote] = useState("");
  const send = (v: "correct" | "incorrect") =>
    api.feedback(result.prediction_id, v).then(() => setNote("Thank you, feedback saved."), (e: Error) => setNote(e.message));
  const c = result.modality_contributions;
  const x = result.url_explanation;
  return (
    <>
      <Card title="Result">
        <p className={`verdict ${result.uncertain ? "unsure" : result.label}`}>
          {result.label.toUpperCase()} · {pct(result.confidence)}{result.uncertain && " · uncertain"}
        </p>
        <p>{result.message}</p>
        <Bars max={1} data={(["phishing", "legitimate"] as const).map((k) => [k, result.probabilities[k], pct(result.probabilities[k])])} />
        <p className="muted">Model {result.model} · {result.inference_ms.toFixed(0)} ms · decision threshold {pct(result.threshold)}</p>
        <p className="muted">{result.disclaimer}</p>
        <button className="ghost" onClick={() => window.print()}>Save as PDF</button>
        {!readOnly && <> Was this right? <button className="ghost" onClick={() => send("correct")}>Correct</button>
          <button className="ghost" onClick={() => send("incorrect")}>Incorrect</button> <span>{note}</span></>}
      </Card>
      {result.unimodal && (
        <Card title="Comparison with single-modality models">
          <table><thead><tr><th>Input</th><th>Class</th><th>Confidence</th></tr></thead><tbody>
            {Object.entries(result.unimodal).map(([k, v]) => <tr key={k}><td>{k}</td><td>{v.label}</td><td>{pct(v.confidence)}</td></tr>)}
            <tr><td><b>both</b></td><td><b>{result.label}</b></td><td><b>{pct(result.confidence)}</b></td></tr>
          </tbody></table>
        </Card>
      )}
      {c && (
        <Card title="Contribution of each modality">
          <Bars data={[["Screenshot", c.image, c.image.toFixed(3)], ["URL", c.url, c.url.toFixed(3)]]} />
          <p className="muted">{c.method}. Positive pushes toward phishing. Baseline {pct(c.baseline_probability)}, fused score {pct(c.raw_probability)}.</p>
        </Card>
      )}
      {result.gradcam && (
        <Card title="Grad-CAM">
          <div className="grid3">
            {(["original", "heatmap", "overlay"] as const).map((k) => <figure key={k}><img src={result.gradcam![k]} alt={k} /><figcaption>{k}</figcaption></figure>)}
          </div>
          <p className="muted">Warm areas influenced the screenshot model toward phishing. This shows model behaviour, not proof of fraud.</p>
        </Card>
      )}
      {x && (
        <Card title={`Most influential URL characteristics (${x.method})`}>
          <Bars data={x.features.map((f) => [`${f.label} = ${f.value}`, f.contribution, f.contribution.toFixed(3)])} />
          <p className="muted">Red pushes toward phishing, green away from it (unit: {x.unit}).</p>
        </Card>
      )}
    </>
  );
}
