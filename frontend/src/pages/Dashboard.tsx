
import { Bars, Card, pct, Status } from "../components/ui";
import { useLoad } from "../hooks/useAsync";
import { api } from "../services/api";
import ModelTable from "../components/ModelTable";

export default function Dashboard() {
  const stats = useLoad(api.statistics);
  const info = useLoad(api.modelInfo);

  const s = stats.data;
  const bars = (o: Record<string, number>): [string, number][] =>
    Object.entries(o);

  return (
    <div className="dashboard-page">
      <section className="dashboard-hero">
        <div>
          <span className="section-eyebrow">PHISHGUARD AI / OVERVIEW</span>
          <h1>Security analytics.</h1>
          <p>
            Monitor your phishing detection activity, prediction trends
            and model performance from one place.
          </p>
        </div>
        <div className="dashboard-icon" aria-hidden="true">
          <span>⌁</span>
          <small>AI MONITORING</small>
        </div>
      </section>

      <section className="dashboard-section">
        <div className="section-heading">
          <div>
            <h2>Activity overview</h2>
            <p className="muted">Statistics based on recorded analyses.</p>
          </div>
          <span className="live-indicator">API DATA</span>
        </div>

        <Status loading={stats.loading} error={stats.error} />

        {s && s.total === 0 && (
          <Card>
            <div className="dashboard-empty">
              <div className="empty-icon">⌕</div>
              <h3>No analyses yet</h3>
              <p>
                Your dashboard will display statistics after your first
                phishing detection analysis.
              </p>
            </div>
          </Card>
        )}

        {s && s.total > 0 && (
          <>
            <div className="dashboard-kpis">
              <Card>
                <div className="kpi-card">
                  <span className="kpi-label">TOTAL ANALYSES</span>
                  <strong>{s.total.toLocaleString()}</strong>
                  <span className="kpi-description">Recorded predictions</span>
                </div>
              </Card>

              <Card>
                <div className="kpi-card">
                  <span className="kpi-label">PHISHING DETECTIONS</span>
                  <strong className="kpi-risk">
                    {pct((s.by_label.phishing ?? 0) / s.total)}
                  </strong>
                  <span className="kpi-description">
                    Share of predictions classified as phishing
                  </span>
                </div>
              </Card>

              <Card>
                <div className="kpi-card">
                  <span className="kpi-label">AVERAGE RESPONSE TIME</span>
                  <strong>
                    {s.mean_inference_ms?.toFixed(0) ?? "—"}
                    <small> ms</small>
                  </strong>
                  <span className="kpi-description">Mean inference latency</span>
                </div>
              </Card>
            </div>

            <div className="dashboard-charts">
              <Card title="Predicted classes">
                <p className="chart-description">
                  Distribution of legitimate and phishing predictions.
                </p>
                <Bars data={bars(s.by_label)} />
              </Card>

              <Card title="Analysis modes">
                <p className="chart-description">
                  Number of predictions by analysis type.
                </p>
                <Bars data={bars(s.by_mode)} />
              </Card>

              <Card title="User feedback">
                <p className="chart-description">
                  Feedback received on recorded predictions.
                </p>
                {Object.keys(s.feedback).length > 0 ? (
                  <Bars data={bars(s.feedback)} />
                ) : (
                  <p className="empty-feedback">No feedback has been recorded yet.</p>
                )}
              </Card>
            </div>
          </>
        )}
      </section>

      <section className="dashboard-section model-performance">
        <div className="section-heading">
          <div>
            <h2>Model performance</h2>
            <p className="muted">
              Evaluation metrics reported by the installed models.
            </p>
          </div>
          <span className="performance-tag">TEST SET</span>
        </div>

        <Status loading={info.loading} error={info.error} />
        <Card>
          <ModelTable info={info.data} />
        </Card>
      </section>

      <footer className="dashboard-footer">
        PhishGuard AI · Educational cybersecurity research prototype
      </footer>
    </div>
  );
}
