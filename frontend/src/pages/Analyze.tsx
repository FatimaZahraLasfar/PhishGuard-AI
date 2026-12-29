
import { FormEvent, useState } from "react";
import ResultView from "../components/ResultView";
import { Card, ImagePicker, Status } from "../components/ui";
import { useAction, useLoad } from "../hooks/useAsync";
import { api, Result } from "../services/api";

const TITLES = {
  image: "Screenshot analysis",
  url: "URL analysis",
  multimodal: "Multimodal analysis",
};

const DESCRIPTIONS = {
  image: "Inspect a website screenshot and identify visual patterns associated with phishing.",
  url: "Examine a website address using machine learning and lexical characteristics.",
  multimodal: "Combine screenshot and URL signals to produce an experimental joint assessment.",
};

const MODES = [
  { id: "image", title: "Screenshot", description: "Analyze a webpage image", icon: "▧" },
  { id: "url", title: "Website URL", description: "Inspect an address", icon: "↗" },
  { id: "multimodal", title: "Multimodal", description: "Combine both inputs", icon: "◈" },
] as const;

export default function Analyze({ mode }: { mode: keyof typeof TITLES }) {
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState("");

  const { data, error, loading, run } = useAction<Result>();
  const modelInfo = useLoad(() => api.modelInfo(), []);

  const multimodalAvailable =
    modelInfo.data?.available.multimodal === true;

  const checkingAvailability =
    mode === "multimodal" && modelInfo.loading;

  const ready =
    (mode === "url" || Boolean(file)) &&
    (mode === "image" || Boolean(url.trim())) &&
    (mode !== "multimodal" || multimodalAvailable);

  const submit = (e: FormEvent) => {
    e.preventDefault();

    if (!ready) return;

    void run(() =>
      mode === "image"
        ? api.predictImage(file!)
        : mode === "url"
          ? api.predictUrl(url.trim())
          : api.predictBoth(file!, url.trim())
    );
  };

  const reset = () => {
    setFile(null);
    setUrl("");
  };

  return (
    <div className={`analyze-page analyze-${mode}`}>
      <section className="analyze-hero">
        <div className="analyze-hero-content">
          <span className="section-eyebrow">PHISHGUARD AI / DETECTION</span>
          <h1>{TITLES[mode]}<span>.</span></h1>
          <p>{DESCRIPTIONS[mode]}</p>

          <div className="analyze-trust">
            <span><i /> AI-powered analysis</span>
            <span><i /> Explainable predictions</span>
          </div>
        </div>

        <div className="analyze-hero-visual" aria-hidden="true">
          <div className="scan-orbit orbit-one" />
          <div className="scan-orbit orbit-two" />
          <div className="scan-core">
            <span>⌕</span>
          </div>
          <div className="scan-label">THREAT DETECTION</div>
        </div>
      </section>

      <section className="analyze-mode-section">
        <div className="analyze-section-heading">
          <div>
            <h2>Choose analysis mode</h2>
            <p className="muted">Select the type of input you want to inspect.</p>
          </div>
        </div>

        <div className="analyze-mode-grid">
          {MODES.map((item) => (
            <a
              key={item.id}
              href={`/${item.id}`}
              className={`analyze-mode-card ${mode === item.id ? "selected" : ""}`}
              aria-current={mode === item.id ? "page" : undefined}
            >
              <span className="analyze-mode-icon">{item.icon}</span>
              <span className="analyze-mode-title">{item.title}</span>
              <span className="analyze-mode-description">{item.description}</span>
              <span className="analyze-mode-arrow">→</span>
            </a>
          ))}
        </div>
      </section>

      {mode === "multimodal" && (
        <section className="multimodal-status">
          {modelInfo.loading && (
            <Card>
              <p className="muted">Checking model availability...</p>
            </Card>
          )}

          {modelInfo.error && (
            <Card>
              <p className="error" role="alert">
                Cannot verify model availability. Please check that the API is running.
              </p>
            </Card>
          )}

          {modelInfo.data && !multimodalAvailable && (
            <Card>
              <div className="availability-message unavailable">
                <span className="availability-icon">!</span>
                <div>
                  <h3>Multimodal analysis unavailable</h3>
                  <p>
                    The screenshot and URL models must both be available
                    before this analysis can run.
                  </p>
                  <p className="muted">
                    You can still use Screenshot Analysis and URL Analysis separately.
                  </p>
                </div>
              </div>
            </Card>
          )}

          {multimodalAvailable && (
            <Card>
              <div className="availability-message experimental">
                <span className="availability-icon">i</span>
                <div>
                  <h3>Experimental multimodal analysis</h3>
                  <p>
                    This mode combines the independently trained screenshot
                    and URL model scores using experimental late fusion.
                  </p>
                  <p className="muted">
                    The fusion has not been trained or validated on paired
                    URL-screenshot samples. Its combined prediction should
                    therefore be interpreted with caution.
                  </p>
                </div>
              </div>
            </Card>
          )}
        </section>
      )}

      <section className="analyze-workspace">
        <div className="analyze-section-heading">
          <div>
            <h2>Submit for analysis</h2>
            <p className="muted">
              Provide the required input and start the detection process.
            </p>
          </div>
          <span className="analyze-step">INPUT / 01</span>
        </div>

        <Card>
          <form className="analyze-form" onSubmit={submit}>
            {mode !== "url" && (
              <div className="analyze-input-block">
                <div className="input-heading">
                  <div>
                    <h3>Website screenshot</h3>
                    <p className="muted">
                      Upload an image of the webpage you want to inspect.
                    </p>
                  </div>
                  <span className="input-number">01</span>
                </div>
                <ImagePicker onPick={setFile} />
              </div>
            )}

            {mode !== "image" && (
              <div className="analyze-input-block">
                <div className="input-heading">
                  <div>
                    <h3>Website address</h3>
                    <p className="muted">
                      Enter the URL you want the model to examine.
                    </p>
                  </div>
                  <span className="input-number">
                    {mode === "multimodal" ? "02" : "01"}
                  </span>
                </div>

                <div className="url-input-wrapper">
                  <span className="url-input-icon">↗</span>
                  <input
                    type="text"
                    placeholder="https://example.com/login"
                    value={url}
                    maxLength={4096}
                    onChange={(e) => setUrl(e.target.value)}
                    aria-label="Website address"
                  />
                </div>

                <p className="input-security-note">
                  <span>ⓘ</span>
                  The address is analysed as text. The website is never visited.
                </p>
              </div>
            )}

            <div className="analyze-form-footer">
              <div>
                <span className="form-security-label">
                  <span className="security-dot" />
                  Analysis runs through your local API
                </span>
                <p className="muted">
                  {mode === "image"
                    ? "Supported image formats depend on the backend."
                    : mode === "url"
                      ? "Make sure the address is entered correctly."
                      : "Both inputs are required for this experimental analysis."}
                </p>
              </div>

              <div className="analyze-form-actions">
                <button
                  type="button"
                  className="ghost analyze-reset"
                  onClick={reset}
                  disabled={loading}
                >
                  Reset
                </button>

                <button
                  type="submit"
                  className="analyze-submit"
                  disabled={!ready || loading || checkingAvailability}
                >
                  {loading
                    ? "Analyzing..."
                    : checkingAvailability
                      ? "Checking availability..."
                      : "Start analysis →"}
                </button>
              </div>
            </div>
          </form>
        </Card>
      </section>

      <section className="analyze-result-section">
        <div className="analyze-section-heading">
          <div>
            <h2>Analysis results</h2>
            <p className="muted">
              Your prediction and model explanations will appear here.
            </p>
          </div>
          <span className="analyze-step">RESULT / 02</span>
        </div>

        <Status loading={loading} error={error} />

        {data ? (
          <ResultView key={data.prediction_id} result={data} />
        ) : (
          !loading && !error && (
            <Card>
              <div className="result-placeholder">
                <div className="result-placeholder-icon">⌁</div>
                <h3>Waiting for an analysis</h3>
                <p>
                  Submit your input above. The detection result,
                  confidence scores and explanations will be displayed here.
                </p>
              </div>
            </Card>
          )
        )}
      </section>

      <footer className="dashboard-footer">
        PhishGuard AI · Educational cybersecurity research prototype
      </footer>
    </div>
  );
}
