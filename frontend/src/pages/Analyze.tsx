import { FormEvent, useState } from "react";
import ResultView from "../components/ResultView";
import { Card, ImagePicker, Status } from "../components/ui";
import { useAction } from "../hooks/useAsync";
import { api, Result } from "../services/api";

const TITLES = { image: "Screenshot analysis", url: "URL analysis", multimodal: "Multimodal analysis" };

export default function Analyze({ mode }: { mode: keyof typeof TITLES }) {
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState("");
  const { data, error, loading, run } = useAction<Result>();
  const ready = (mode === "url" || file) && (mode === "image" || url.trim());
  const submit = (e: FormEvent) => {
    e.preventDefault();
    void run(() => mode === "image" ? api.predictImage(file!) : mode === "url" ? api.predictUrl(url.trim()) : api.predictBoth(file!, url.trim()));
  };
  return (
    <>
      <h1>{TITLES[mode]}</h1>
      <Card>
        <form onSubmit={submit}>
          {mode !== "url" && <ImagePicker onPick={setFile} />}
          {mode !== "image" && <input type="text" placeholder="https://example.com/login" value={url} maxLength={4096}
            onChange={(e) => setUrl(e.target.value)} aria-label="Website address" />}
          {mode !== "image" && <p className="muted">The address is analysed as text. It is never visited.</p>}
          <button disabled={!ready || loading}>Analyse</button>
        </form>
      </Card>
      <Status loading={loading} error={error} />
      {data && <ResultView key={data.prediction_id} result={data} />}
    </>
  );
}
