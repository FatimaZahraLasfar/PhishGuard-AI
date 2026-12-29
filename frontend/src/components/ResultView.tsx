
import { useState } from "react";
import { api, Result } from "../services/api";
import { Bars, Card, pct } from "./ui";

export default function ResultView({
  result,
  readOnly = false,
}: {
  result: Result;
  readOnly?: boolean;
}) {
  const [note, setNote] = useState("");
  const [sending, setSending] = useState(false);

  const send = async (value: "correct" | "incorrect") => {
    setSending(true);
    setNote("");

    try {
      await api.feedback(result.prediction_id, value);
      setNote("Thank you. Your feedback has been saved.");
    } catch (e) {
      setNote(e instanceof Error ? e.message : "Unable to save feedback.");
    } finally {
      setSending(false);
    }
  };

  const contributions = result.modality_contributions;
  const explanation = result.url_explanation;

  const verdictClass = result.uncertain
    ? "unsure"
    : result.label === "phishing"
      ? "phishing"
      : "legitimate";

  const verdictTitle = result.uncertain
    ? "Uncertain prediction"
    : result.label === "phishing"
      ? "Potential phishing detected"
      : "Likely legitimate";

  return (
    <div className="result-view">
      <Card>
        <div className={`result-header result-${verdictClass}`}>
          <div>
            <span className="result-eyebrow">DETECTION VERDICT</span>
            <h2>{verdictTitle}</h2>
            <span className="result-classification">
              {result.label.toUpperCase()}
              {result.uncertain && " · UNCERTAIN"}
            </span>
          </div>

          <div className="result-confidence">
            <strong>{pct(result.confidence)}</strong>
            <span>Confidence</span>
          </div>
        </div>

        <div className="result-message">
          <p>{result.message}</p>
        </div>

        <div className="result-subheading">
          <h3>Prediction probabilities</h3>
          <span className="muted">Model output</span>
        </div>

        <div className="result-probabilities">
          <div className="probability-item">
            <div className="probability-heading">
              <span>Phishing</span>
              <strong>{pct(result.probabilities.phishing)}</strong>
            </div>
            <div className="probability-track">
              <div
                className="probability-fill probability-risk"
                style={{
                  width: `${Math.max(0, Math.min(100, result.probabilities.phishing * 100))}%`,
                }}
              />
            </div>
          </div>

          <div className="probability-item">
            <div className="probability-heading">
              <span>Legitimate</span>
              <strong>{pct(result.probabilities.legitimate)}</strong>
            </div>
            <div className="probability-track">
              <div
                className="probability-fill probability-safe"
                style={{
                  width: `${Math.max(0, Math.min(100, result.probabilities.legitimate * 100))}%`,
                }}
              />
            </div>
          </div>
        </div>

        <div className="result-metadata">
          <div>
            <span>MODEL</span>
            <strong>{result.model}</strong>
          </div>
          <div>
            <span>INFERENCE TIME</span>
            <strong>{result.inference_ms.toFixed(0)} ms</strong>
          </div>
          <div>
            <span>DECISION THRESHOLD</span>
            <strong>{pct(result.threshold)}</strong>
          </div>
        </div>

        <p className="result-disclaimer">{result.disclaimer}</p>

        <div className="result-actions">
          <button
            type="button"
            className="ghost"
            onClick={() => window.print()}
          >
            Save as PDF
          </button>

          {!readOnly && (
            <div className="result-feedback">
              <span>Was this prediction helpful?</span>
              <button
                type="button"
                className="ghost"
                disabled={sending}
                onClick={() => void send("correct")}
              >
                Correct
              </button>
              <button
                type="button"
                className="ghost"
                disabled={sending}
                onClick={() => void send("incorrect")}
              >
                Incorrect
              </button>
            </div>
          )}
        </div>

        {note && (
          <p className="result-feedback-note" role="status">
            {note}
          </p>
        )}
      </Card>

      {result.unimodal && (
        <Card title="Single-modality comparison">
          <p className="result-section-description">
            Compare the individual model predictions with the combined result.
          </p>

          <div className="result-table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Input</th>
                  <th>Classification</th>
                  <th>Confidence</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(result.unimodal).map(([key, value]) => (
                  <tr key={key}>
                    <td>{key}</td>
                    <td>{value.label}</td>
                    <td>{pct(value.confidence)}</td>
                  </tr>
                ))}
                <tr className="result-combined-row">
                  <td><strong>Combined result</strong></td>
                  <td><strong>{result.label}</strong></td>
                  <td><strong>{pct(result.confidence)}</strong></td>
                </tr>
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {contributions && (
        <Card title="Modality contributions">
          <p className="result-section-description">
            Experimental contribution values for the screenshot and URL inputs.
          </p>

          <Bars
            data={[
              ["Screenshot", contributions.image, contributions.image.toFixed(3)],
              ["URL", contributions.url, contributions.url.toFixed(3)],
            ]}
          />

          <div className="result-method-note">
            <strong>Method:</strong> {contributions.method}
            <p>
              Positive contributions push the score toward phishing.
              Baseline: {pct(contributions.baseline_probability)}.
              Combined score: {pct(contributions.raw_probability)}.
            </p>
            <p>
              These values describe the experimental fusion method;
              they are not Shapley values or proof of causality.
            </p>
          </div>
        </Card>
      )}

      {result.gradcam && (
        <Card title="Visual explanation · Grad-CAM">
          <p className="result-section-description">
            Visualize the regions that influenced the screenshot model.
          </p>

          <div className="result-visual-grid">
            {(["original", "heatmap", "overlay"] as const).map((key) => (
              <figure key={key}>
                <img src={result.gradcam![key]} alt={`Grad-CAM ${key}`} />
                <figcaption>{key}</figcaption>
              </figure>
            ))}
          </div>

          <p className="result-method-note">
            Warm areas indicate regions that influenced the screenshot
            model toward phishing. This visualization describes model
            behaviour, not proof of fraud.
          </p>
        </Card>
      )}

      {explanation && (
        <Card title="URL explanation · Feature contributions">
          <p className="result-section-description">
            Characteristics of the URL that influenced the model prediction.
          </p>

          <Bars
            data={explanation.features.map((feature) => [
              `${feature.label} = ${feature.value}`,
              feature.contribution,
              feature.contribution.toFixed(3),
            ])}
          />

          <p className="result-method-note">
            Red indicates a contribution toward phishing, while green
            indicates a contribution away from phishing.
            Unit: {explanation.unit}. Method: {explanation.method}.
          </p>
        </Card>
      )}
    </div>
  );
}
