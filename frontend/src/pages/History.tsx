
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
    const q = new URLSearchParams({
      limit: "20",
      offset: String(page * 20),
    });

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

  const filter =
    (set: (v: string) => void) =>
    (e: { target: { value: string } }) => {
      set(e.target.value);
      setPage(0);
    };

  const totalPages = list.data
    ? Math.ceil(list.data.total / 20)
    : 0;

  return (
    <div className="history-page">
      <section className="history-hero">
        <div>
          <span className="section-eyebrow">PHISHGUARD AI / ACTIVITY</span>
          <h1>Analysis history.</h1>
          <p>
            Review previous phishing analyses, inspect their results
            and manage recorded predictions.
          </p>
        </div>

        <div className="history-hero-icon" aria-hidden="true">
          <span>◷</span>
          <small>RECORDS</small>
        </div>
      </section>

      <section className="history-section">
        <div className="section-heading">
          <div>
            <h2>Prediction records</h2>
            <p className="muted">
              Search and filter your previous analyses.
            </p>
          </div>

          <a className="button history-export" href={api.exportUrl}>
            Export CSV
          </a>
        </div>

        <Card>
          <div className="history-filters">
            <div className="history-search">
              <label htmlFor="history-search">Search URL</label>
              <input
                id="history-search"
                type="text"
                placeholder="Search in URLs..."
                value={search}
                onChange={filter(setSearch)}
              />
            </div>

            <div className="history-filter">
              <label htmlFor="history-label">Classification</label>
              <select
                id="history-label"
                value={label}
                onChange={filter(setLabel)}
              >
                <option value="">All classes</option>
                <option value="phishing">Phishing</option>
                <option value="legitimate">Legitimate</option>
              </select>
            </div>

            <div className="history-filter">
              <label htmlFor="history-mode">Analysis mode</label>
              <select
                id="history-mode"
                value={mode}
                onChange={filter(setMode)}
              >
                <option value="">All modes</option>
                <option value="image">Image</option>
                <option value="url">URL</option>
                <option value="multimodal">Multimodal</option>
              </select>
            </div>
          </div>

          <div className="history-results-heading">
            <div>
              <h3>Recent analyses</h3>
              <span className="muted">
                {list.data
                  ? `${list.data.total} records found`
                  : "Loading records..."}
              </span>
            </div>
          </div>

          <Status loading={list.loading} error={list.error} />

          {list.data?.total === 0 && (
            <div className="history-empty">
              <span>⌕</span>
              <h3>No matching predictions</h3>
              <p>
                Try changing your search terms or filters.
              </p>
            </div>
          )}

          {!!list.data?.total && (
            <>
              <div className="history-table-wrapper">
                <table className="history-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Mode</th>
                      <th>URL</th>
                      <th>Classification</th>
                      <th>Confidence</th>
                      <th>Feedback</th>
                      <th>Actions</th>
                    </tr>
                  </thead>

                  <tbody>
                    {list.data.items.map((r) => (
                      <tr key={r.id}>
                        <td className="history-date">
                          {new Date(r.created_at).toLocaleString()}
                        </td>

                        <td>
                          <span className={`mode-badge mode-${r.mode}`}>
                            {r.mode}
                          </span>
                        </td>

                        <td className="url history-url" title={r.url ?? ""}>
                          {r.url ?? "—"}
                        </td>

                        <td>
                          <span
                            className={`label-badge ${
                              r.label === "phishing"
                                ? "label-phishing"
                                : r.label === "legitimate"
                                  ? "label-legitimate"
                                  : "label-unknown"
                            }`}
                          >
                            {r.label}
                          </span>
                        </td>

                        <td className="history-confidence">
                          {pct(r.confidence)}
                        </td>

                        <td className="history-feedback">
                          {r.feedback ?? "—"}
                        </td>

                        <td>
                          <div className="history-actions">
                            <button
                              className="ghost"
                              onClick={() => detail.run(() => api.item(r.id))}
                            >
                              Details
                            </button>

                            <button
                              className="ghost history-delete"
                              onClick={() => remove(r.id)}
                            >
                              Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="history-pagination">
                <span className="muted">
                  Page {page + 1} of {totalPages}
                </span>

                <div>
                  <button
                    className="ghost"
                    disabled={page === 0}
                    onClick={() => setPage(page - 1)}
                  >
                    Previous
                  </button>

                  <button
                    className="ghost"
                    disabled={(page + 1) * 20 >= list.data.total}
                    onClick={() => setPage(page + 1)}
                  >
                    Next
                  </button>
                </div>
              </div>
            </>
          )}
        </Card>
      </section>

      <section className="history-detail-section">
        <div className="section-heading">
          <div>
            <h2>Prediction details</h2>
            <p className="muted">
              Select a record to inspect its complete analysis.
            </p>
          </div>
        </div>

        <Status loading={detail.loading} error={detail.error} />

        {detail.data?.details ? (
          <div className="history-detail">
            <ResultView
              result={{
                ...detail.data.details,
                prediction_id: detail.data.id,
              }}
              readOnly
            />
          </div>
        ) : (
          !detail.loading && (
            <Card>
              <div className="history-detail-empty">
                Select <strong>Details</strong> on a prediction above
                to display its result here.
              </div>
            </Card>
          )
        )}
      </section>

      <footer className="dashboard-footer">
        PhishGuard AI · Analysis history
      </footer>
    </div>
  );
}
