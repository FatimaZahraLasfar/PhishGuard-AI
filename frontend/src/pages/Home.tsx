import { Link } from "react-router-dom";
import { Card, pct } from "../components/ui";
import { useLoad } from "../hooks/useAsync";
import { api } from "../services/api";

export default function Home() {
  const { data, error } = useLoad(api.modelInfo);
  const t = data?.training;
  const best = t?.best_model ? t.models[t.best_model] : null;
  return (
    <>
      <div className="hero">
        <h1>Is this web page trying to steal your data?</h1>
        <p>PhishGuard AI studies a page's screenshot and address with deep learning and explains its estimate.</p>
        <Link className="button" to="/multimodal">Start an analysis</Link>
      </div>
      <Card title="What is phishing?">
        <p>A fraudulent site imitates a trusted one to collect passwords, card numbers or codes.</p>
        <p className="example">Example: <code>http://paypa1-secure.example/login</code> showing a copy of a payment sign-in form.</p>
      </Card>
      <Card title="Project figures">
        {error && <p className="error">{error}</p>}
        {!error && !t && <p>No trained model is installed yet, so there are no figures to show.</p>}
        {t && <div className="grid3">
          <div className="stat"><b>{t.dataset.raw_images.toLocaleString()}</b>screenshots ({t.dataset.source})</div>
          <div className="stat"><b>{pct(best?.recall)}</b>phishing recall on the test set</div>
          <div className="stat"><b>{pct(best?.f1)}</b>test F1 ({t.best_model})</div>
        </div>}
      </Card>
      <p className="muted">Educational prototype, not a security product. Predictions are produced by artificial intelligence.</p>
    </>
  );
}
