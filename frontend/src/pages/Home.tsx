
import { Link } from "react-router-dom";
import { Card, pct } from "../components/ui";
import { useLoad } from "../hooks/useAsync";
import { api } from "../services/api";

export default function Home() {
  const { data, error } = useLoad(api.modelInfo);
  const t = data?.training;
  const best = t?.best_model ? t.models[t.best_model] : null;

  return (
    <div className="home-page">

      {/* HERO */}
      <section className="home-hero">
        <div className="hero-content">
          <div className="hero-eyebrow">
            <span className="status-dot" />
            AI-POWERED WEB SECURITY
          </div>

          <h1>
            Browse smarter.
            <br />
            <span>Stay protected.</span>
          </h1>

          <p className="hero-description">
            Is this website really safe?
            PhishGuard AI analyzes website screenshots and URLs
            using deep learning to identify potential phishing threats
            and explain its predictions.
          </p>

          <div className="hero-actions">
            <Link className="button hero-primary" to="/multimodal">
              Analyze a website <span>→</span>
            </Link>

            <Link className="hero-secondary" to="/url">
              Try URL analysis
            </Link>
          </div>

          <div className="hero-trust">
            <span>✓</span> Screenshot analysis
            <span>✓</span> URL inspection
            <span>✓</span> Explainable AI
          </div>
        </div>

        <div className="hero-visual">
          <div className="visual-glow" />

          <div className="security-window">
            <div className="window-header">
              <div className="window-dots">
                <i />
                <i />
                <i />
              </div>
              <span>PhishGuard AI / Scanner</span>
              <span className="window-lock">◆</span>
            </div>

            <div className="scan-content">
              <div className="scan-icon">⌕</div>
              <p className="scan-label">WEBSITE SECURITY SCAN</p>
              <h3>Analyze before you trust.</h3>

              <div className="scan-url">
                <span>⌁</span>
                example-website.com
                <span className="scan-check">✓</span>
              </div>

              <div className="scan-progress">
                <span />
              </div>

              <div className="scan-footer">
                <span>AI-powered detection</span>
                <span>Ready to scan</span>
              </div>
            </div>

            <div className="floating-security">
              <span>✦</span>
              Explainable AI
            </div>
          </div>
        </div>
      </section>

      {/* FEATURES */}
      <section className="home-section">
        <div className="section-heading">
          <span className="section-eyebrow">WHAT WE ANALYZE</span>
          <h2>One platform. Three ways to detect threats.</h2>
          <p>
            Combine different perspectives to better understand
            suspicious websites.
          </p>
        </div>

        <div className="feature-grid">
          <Link to="/image" className="feature-card">
            <div className="feature-icon image-icon">▧</div>
            <h3>Screenshot Analysis</h3>
            <p>
              Examine the visual appearance of a website
              and detect suspicious patterns in its interface.
            </p>
            <span className="feature-link">Explore image analysis →</span>
          </Link>

          <Link to="/url" className="feature-card">
            <div className="feature-icon url-icon">⌁</div>
            <h3>URL Analysis</h3>
            <p>
              Inspect URL characteristics and identify
              patterns commonly associated with phishing.
            </p>
            <span className="feature-link">Explore URL analysis →</span>
          </Link>

          <Link to="/multimodal" className="feature-card featured">
            <div className="feature-icon multi-icon">✧</div>
            <span className="feature-tag">COMBINED ANALYSIS</span>
            <h3>Multimodal Detection</h3>
            <p>
              Combine screenshot and URL predictions
              to obtain a broader security assessment.
            </p>
            <span className="feature-link">Try multimodal analysis →</span>
          </Link>
        </div>
      </section>

      {/* PROJECT FIGURES */}
      <section className="home-section">
        <div className="section-heading">
          <span className="section-eyebrow">PROJECT OVERVIEW</span>
          <h2>Built with machine learning.</h2>
          <p>
            A look at the dataset and the performance
            of the project's selected model.
          </p>
        </div>

        <Card title="PhishGuard AI — Model statistics">
          {error && <p className="error">{error}</p>}

          {!error && !t && (
            <p className="muted">
              No training information is currently available.
            </p>
          )}

          {t && (
            <div className="home-stats">
              <div className="home-stat">
                <span className="stat-icon">▧</span>
                <b>{t.dataset.raw_images.toLocaleString()}</b>
                <span className="stat-label">Screenshots in dataset</span>
                <span className="stat-detail">{t.dataset.source}</span>
              </div>

              <div className="home-stat">
                <span className="stat-icon">◈</span>
                <b>{pct(best?.recall)}</b>
                <span className="stat-label">Phishing recall</span>
                <span className="stat-detail">Test set</span>
              </div>

              <div className="home-stat">
                <span className="stat-icon">✦</span>
                <b>{pct(best?.f1)}</b>
                <span className="stat-label">F1-score</span>
                <span className="stat-detail">{t.best_model}</span>
              </div>
            </div>
          )}
        </Card>
      </section>

      {/* HOW IT WORKS */}
      <section className="home-section how-section">
        <div className="section-heading">
          <span className="section-eyebrow">SIMPLE WORKFLOW</span>
          <h2>Security analysis in three steps.</h2>
        </div>

        <div className="steps-grid">
          <div className="step">
            <span>01</span>
            <h3>Submit</h3>
            <p>Provide a website URL, a screenshot, or both.</p>
          </div>

          <div className="step">
            <span>02</span>
            <h3>Analyze</h3>
            <p>AI models examine the provided information.</p>
          </div>

          <div className="step">
            <span>03</span>
            <h3>Understand</h3>
            <p>Explore the prediction, confidence and explanations.</p>
          </div>
        </div>
      </section>

      {/* FINAL CTA */}
      <section className="home-cta">
        <div>
          <span className="section-eyebrow">READY TO GET STARTED?</span>
          <h2>Don't trust a website blindly.</h2>
          <p>Analyze a suspicious website with PhishGuard AI.</p>
        </div>

        <Link className="button hero-primary" to="/multimodal">
          Start analyzing →
        </Link>
      </section>

      <footer className="home-footer">
        <strong>PhishGuard AI</strong>
        <p>
          Educational and research prototype. Not a security guarantee.
          Always verify suspicious websites independently.
        </p>
      </footer>

    </div>
  );
}
