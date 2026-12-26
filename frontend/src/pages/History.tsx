import { useState } from "react";
import ResultView from "../components/ResultView";
import { Card, pct, Status } from "../components/ui";
import { useAction, useLoad } from "../hooks/useAsync";
import { api, HistoryItem } from "../services/api";

export default function History() {
  const [label, setLabel] = useState("");
  const [mode, setMode] = useState("");
  const [search, setSearch] = useState("");
  const [version, setVersion] = useState(0);
  const [page, setPage] = useState(0);
  const list = useLoad(() => {
    const q = new URLSearchParams({ limit: "20", offset: String(page * 20) });
    if (label) q.set("label", label);
    if (mode) q.set("mode", mode);
    if (search) q.set("search", search);
    return api.history(q);
  }, [label, mode, search, page, version]);
  const detail = useAction<HistoryItem>();
  const remove = async (id: number) => {
    if (!confirm("Delete this prediction?")) return;
    await api.remove(id);
    setVersion((v) => v + 1);
    void detail.run(async () => undefined as unknown as HistoryItem);
  };
  const filter = (set: (v: string) => void) => (e: { target: { value: string } }) => { set(e.target.value); setPage(0); };
  return (
    <>
      <h1>History</h1>
      <Card>
        <div className="filters">
          <input type="text" placeholder="Search in URLs" value={search} onChange={filter(setSearch)} />
          <select value={label} onChange={filter(setLabel)} aria-label="Class"><option value="">All classes</option><option>phishing</option><option>legitimate</option></select>
          <select value={mode} onChange={filter(setMode)} aria-label="Mode"><option value="">All modes</option><option>image</option><option>url</option><option>multimodal</option></select>
          <a className="button" href={api.exportUrl}>Export CSV</a>
        </div>
        <Status loading={list.loading} error={list.error} />
        {list.data?.total === 0 && <p>No predictions match.</p>}
        {!!list.data?.total && <table>
          <thead><tr><th>Date</th><th>Mode</th><th>URL</th><th>Class</th><th>Confidence</th><th>Feedback</th><th /></tr></thead>
          <tbody>{list.data.items.map((r) => <tr key={r.id}>
            <td>{new Date(r.created_at).toLocaleString()}</td><td>{r.mode}</td><td className="url">{r.url ?? "-"}</td>
            <td className={r.label}>{r.label}</td><td>{pct(r.confidence)}</td><td>{r.feedback ?? "-"}</td>
            <td><button className="ghost" onClick={() => detail.run(() => api.item(r.id))}>Details</button>
              <button className="ghost" onClick={() => remove(r.id)}>Delete</button></td>
          </tr>)}</tbody>
        </table>}
        {!!list.data?.total && <p><button className="ghost" disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</button>
          page {page + 1} / {Math.ceil(list.data.total / 20)}
          <button className="ghost" disabled={(page + 1) * 20 >= list.data.total} onClick={() => setPage(page + 1)}>Next</button></p>}
      </Card>
      <Status loading={detail.loading} error={detail.error} />
      {detail.data?.details && <ResultView result={{ ...detail.data.details, prediction_id: detail.data.id }} readOnly />}
    </>
  );
}
