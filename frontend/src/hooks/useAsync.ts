import { useCallback, useEffect, useState } from "react";

export function useAction<T>() {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const run = useCallback(async (fn: () => Promise<T>) => {
    setLoading(true); setError(""); setData(undefined);
    try { setData(await fn()); }
    catch (e) { setError(e instanceof Error ? e.message : String(e)); }
    finally { setLoading(false); }
  }, []);
  return { data, error, loading, run };
}

export function useLoad<T>(fn: () => Promise<T>, deps: unknown[] = []) {
  const state = useAction<T>();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { void state.run(fn); }, deps);
  return state;
}
