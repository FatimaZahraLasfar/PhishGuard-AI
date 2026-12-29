
import { Card, Status } from "../components/ui";
import ModelTable from "../components/ModelTable";
import { useLoad } from "../hooks/useAsync";
import { api } from "../services/api";

export default function About() {
  const { data, error, loading } = useLoad(api.modelInfo);
  const training = data?.training;
  const dataset = training?.dataset;

  return (
    <div className="about-page">

      {/* PAGE HEADER */}
      <section className="about-hero">
        <div className="about-eyebrow">
          <span className="about-dot" />
          PROJECT DOCUMENTATION
        </div>

        <h1>
          Behind the <span>intelligence.</span>
        </h1>

        <p>
          Discover the architecture, machine learning models,
          evaluation methodology and current limitations
          of PhishGuard AI.
        </p>

        <div className="about-meta">
          <span>Deep Learning</span>
          <span>Computer Vision</span>
          <span>Explainable AI</span>
        </div>
      </section>

      <Status loading={loading} error={error} />

      {/* ARCHITECTURE */}
      <section className="about-section">
        <div className="about-section-heading">
          <span className="about-label">01 / SYSTEM DESIGN</span>
          <h2>Model architecture</h2>
          <p>
            Two independent models analyze different aspects
            of a website. Their calibrated predictions are
            combined through experimental late fusion.
          </p>
        </div>

        <Card title="PhishGuard AI — Inference pipeline">
          <div className="architecture">

            <div className="architecture-inputs">
              <div className="architecture-node">
                <span className="architecture-icon">▧</span>
                <div>
                  <strong>Website screenshot</strong>
                  <small>Image input</small>
                </div>
              </div>

              <div className="architecture-node">
                <span className="architecture-icon">⌁</span>
                <div>
                  <strong>Website URL</strong>
                  <small>18 lexical features</small>
                </div>
              </div>
            </div>

            <div className="architecture-branches">
              <div className="architecture-branch image-branch">
                <span>01 · COMPUTER VISION</span>
                <strong>EfficientNetB0</strong>
                <small>Visual feature extraction</small>
                <div className="architecture-output">
                  Image probability
                </div>
              </div>

              <div className="architecture-branch url-branch">
                <span>02 · URL CLASSIFICATION</span>
                <strong>MLP Neural Network</strong>
                <small>URL feature classification</small>
                <div className="architecture-output">
                  URL probability
                </div>
              </div>
            </div>

            <div className="architecture-fusion">
              <span className="fusion-symbol">✧</span>
              <strong>Experimental late fusion</strong>
              <p>
                50% calibrated image score + 50% calibrated URL score
              </p>
              <div className="fusion-result">
                <span>FINAL OUTPUT</span>
                <strong>Phishing / Legitimate</strong>
              </div>
            </div>

          </div>

          <p className="architecture-note">
            The two models are trained independently. The combined
            prediction is experimental and has not been validated
            on paired URL-screenshot samples.
          </p>
        </Card>
      </section>
{/* MACHINE LEARNING & DEEP LEARNING */}
<section className="about-section">
  <div className="about-section-heading">
    <span className="about-label">02 / AI MODELS</span>
    <h2>Machine Learning & Deep Learning</h2>
    <p>
      Several machine learning and deep learning architectures
      were implemented and evaluated before selecting the
      models deployed in PhishGuard AI.
    </p>
  </div>

  <div className="limitations-grid">
    <div className="limitation-card">
      <span>01 / MACHINE LEARNING</span>
      <h3>URL Classification</h3>
      <p>
        Three models were evaluated for phishing URL detection:
      </p>
      <ul>
        <li>Logistic Regression (U1)</li>
        <li>XGBoost (U2)</li>
        <li>Multi-Layer Perceptron (U3)</li>
      </ul>
      <p>
        <strong>Selected model: U3 – MLP</strong>
      </p>
    </div>

    <div className="limitation-card">
      <span>02 / DEEP LEARNING</span>
      <h3>Screenshot Classification</h3>
      <p>
        Three visual architectures were evaluated:
      </p>
      <ul>
        <li>CNN (V0)</li>
        <li>EfficientNet with frozen feature extraction (V1)</li>
        <li>Fine-tuned EfficientNet (V2)</li>
      </ul>
      <p>
        <strong>Selected model: V2 – Fine-tuned EfficientNet</strong>
      </p>
    </div>
  </div>

  <Card title="Experimental multimodal approach">
    <p>
      The experimental late-fusion approach combines the
      calibrated predictions of the selected URL and image
      models, using equal weights (50% each).
    </p>
    <p className="muted">
      This fusion has not been trained or validated on paired
      URL-screenshot samples.
    </p>
  </Card>
</section>
      {/* DATASET */}
      <section className="about-section">
        <div className="about-section-heading">
          <span className="about-label">02 / DATA</span>
          <h2>Dataset and methodology</h2>
          <p>
            The project uses separate image and URL datasets
            for training and evaluation.
          </p>
        </div>

        <Card title="Dataset overview">
          {dataset ? (
            <>
              <div className="dataset-grid">
                <div className="dataset-item">
                  <span>▧</span>
                  <strong>
                    {dataset.raw_images.toLocaleString()}
                  </strong>
                  <small>Raw screenshots</small>
                </div>

                <div className="dataset-item">
                  <span>⌁</span>
                  <strong>
                    {dataset.raw_urls.toLocaleString()}
                  </strong>
                  <small>Raw URLs</small>
                </div>

                <div className="dataset-item">
                  <span>◈</span>
                  <strong>
                    {dataset.paired ? "Yes" : "No"}
                  </strong>
                  <small>Paired samples</small>
                </div>
              </div>

              <div className="dataset-source">
                <span>DATA SOURCE</span>
                <strong>{dataset.source}</strong>
              </div>
            </>
          ) : (
            <p className="muted">
              Dataset information is not currently available.
            </p>
          )}
        </Card>

        <Card title="Training methodology">
          <div className="method-list">
            <div>
              <span className="method-number">01</span>
              <div>
                <strong>Preprocessing</strong>
                <p>
                  Screenshot preprocessing and URL lexical
                  feature extraction.
                </p>
              </div>
            </div>

            <div>
              <span className="method-number">02</span>
              <div>
                <strong>Model training</strong>
                <p>
                  Independent training of visual and URL
                  classification models.
                </p>
              </div>
            </div>

            <div>
              <span className="method-number">03</span>
              <div>
                <strong>Calibration</strong>
                <p>
                  Temperature calibration and decision
                  threshold selection using validation data.
                </p>
              </div>
            </div>

            <div>
              <span className="method-number">04</span>
              <div>
                <strong>Experimental fusion</strong>
                <p>
                  Combination of calibrated predictions
                  with equal modality weights.
                </p>
              </div>
            </div>
          </div>
        </Card>
      </section>

      {/* EVALUATION */}
      <section className="about-section">
        <div className="about-section-heading">
          <span className="about-label">03 / PERFORMANCE</span>
          <h2>Model evaluation</h2>
          <p>
            Compare the individual models using their
            reported test-set metrics.
          </p>
        </div>

        <Card title="Evaluation results">
          <ModelTable info={data} />
        </Card>
      </section>

      {/* LIMITATIONS */}
      <section className="about-section">
        <div className="about-section-heading">
          <span className="about-label">04 / TRANSPARENCY</span>
          <h2>Limitations and responsible use</h2>
          <p>
            Understanding what the system can and cannot do
            is essential when interpreting its predictions.
          </p>
        </div>

        <div className="limitations-grid">
          <div className="limitation-card">
            <span>01</span>
            <h3>Generalization</h3>
            <p>
              Website designs and phishing techniques evolve.
              Performance on unseen attacks is not guaranteed.
            </p>
          </div>

          <div className="limitation-card">
            <span>02</span>
            <h3>Dataset bias</h3>
            <p>
              Dataset collection patterns and duplicated
              characteristics can influence evaluation scores.
            </p>
          </div>

          <div className="limitation-card">
            <span>03</span>
            <h3>Visual variations</h3>
            <p>
              Browser, resolution, rendering and screenshot
              quality may affect image predictions.
            </p>
          </div>

          <div className="limitation-card warning-card">
            <span>04</span>
            <h3>Experimental fusion</h3>
            <p>
              The combined prediction has not been trained
              or validated on paired URL-screenshot data.
            </p>
          </div>
        </div>
      </section>

      {/* DISCLAIMER */}
      <div className="about-disclaimer">
        <span>ⓘ</span>
        <div>
          <strong>Educational research prototype</strong>
          <p>
            PhishGuard AI provides AI-generated estimates,
            not definitive security verdicts. Never rely
            exclusively on its predictions to determine
            whether a website is safe.
          </p>
        </div>
      </div>

    </div>
  );
}
