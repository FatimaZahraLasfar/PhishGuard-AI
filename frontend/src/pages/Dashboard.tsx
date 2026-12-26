import { Bars, Card, pct, Status } from "../components/ui";
import { useLoad } from "../hooks/useAsync";
import { api } from "../services/api";
import ModelTable from "../components/ModelTable";

export default function Dashboard() {
  const stats = useLoad(api.statistics);
  const info = useLoad(api.modelInfo);
  const s = stats.data;
  const bars = (o: Record<string, number>): [string, number][] => Object.entries(o);
  return (
    <>
      <h1>Statistics</h1>
      <Status loading={stats.loading} error={stats.error} />
      {s && s.total === 0 && <Card><p>No predictions yet. Run an analysis first.</p></Card>}
      {s && s.total > 0 && <>
        <div className="grid3">
          <Card><div className="stat"><b>{s.total}</b>predictions</div></Card>
          <Card><div className="stat"><b>{pct((s.by_label.phishing ?? 0) / s.total)}</b>classed as phishing</div></Card>
          <Card><div className="stat"><b>{s.mean_inference_ms?.toFixed(0)} ms</b>mean inference time</div></Card>
        </div>
        <Card title="Predicted classes"><Bars data={bars(s.by_label)} /></Card>
        <Card title="Analysis modes"><Bars data={bars(s.by_mode)} /></Card>
        <Card title="User feedback">{Object.keys(s.feedback).length ? <Bars data={bars(s.feedback)} /> : <p>No feedback yet.</p>}</Card>
      </>}
      <Card title="Model performance (test set)"><ModelTable info={info.data} /></Card>
    </>
  );
}
