import { useCallback, useEffect, useRef, useState } from "react";

/** Run an async loader on mount (and when deps change); exposes data/error/loading/reload. */
export function useLoad(loader, deps = []) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const loaderRef = useRef(loader);
  loaderRef.current = loader;

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setData(await loaderRef.current());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, deps);

  useEffect(() => {
    load();
  }, [load]);

  return { data, error, loading, reload: load };
}

/** Wrap an async action: tracks `busy`, and reports success/failure through `notify`. */
export function useAction(notify) {
  const [busy, setBusy] = useState(false);
  const run = useCallback(
    async (fn, successMessage) => {
      setBusy(true);
      try {
        const result = await fn();
        if (successMessage) notify({ kind: "ok", text: successMessage });
        return result;
      } catch (e) {
        notify({ kind: "error", text: e.message });
        return undefined;
      } finally {
        setBusy(false);
      }
    },
    [notify]
  );
  return { busy, run };
}
