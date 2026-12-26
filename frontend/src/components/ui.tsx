import { ReactNode, useEffect, useState } from "react";

export const pct = (v: number | null | undefined) => (v == null ? "n/a" : `${(v * 100).toFixed(1)}%`);

export function Status({ loading, error }: { loading: boolean; error: string }) {
  if (loading) return <p className="loading" role="status">Analysing…</p>;
  return error ? <p className="error" role="alert">{error}</p> : null;
}

export function Card({ title, children }: { title?: string; children: ReactNode }) {
  return <section className="card">{title && <h2>{title}</h2>}{children}</section>;
}

export function Bars({ data, max }: { data: [string, number, string?][]; max?: number }) {
  const top = max ?? Math.max(...data.map((d) => Math.abs(d[1])), 1e-9);
  return (
    <div>
      {data.map(([label, value, text]) => (
        <div className="bar" key={label}>
          <span>{label}</span>
          <div><i className={value < 0 || label === "legitimate" ? "safe" : "risk"} style={{ width: `${(Math.abs(value) / top) * 100}%` }} /></div>
          <b>{text ?? value}</b>
        </div>
      ))}
    </div>
  );
}

export function ImagePicker({ onPick }: { onPick: (f: File | null) => void }) {
  const [preview, setPreview] = useState("");
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);
  return (
    <label className="drop"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => { e.preventDefault(); const f = e.dataTransfer.files[0]; if (f) { onPick(f); setPreview(URL.createObjectURL(f)); } }}>
      {preview ? <img src={preview} alt="Selected screenshot" /> : <span>Drop a screenshot here, or click to choose (PNG, JPEG, WebP, max 5 MB)</span>}
      <input type="file" accept="image/png,image/jpeg,image/webp"
        onChange={(e) => { const f = e.target.files?.[0] ?? null; onPick(f); setPreview(f ? URL.createObjectURL(f) : ""); }} />
    </label>
  );
}
