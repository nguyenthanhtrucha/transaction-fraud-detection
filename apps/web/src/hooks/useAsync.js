import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * useAsync(fn, deps) — run an async loader, track { data, error, loading }, and
 * expose reload(). Stale responses are dropped when deps change or on unmount.
 *
 *   const { data, error, loading, reload } = useAsync(() => getAlert(id), [id]);
 */
export function useAsync(fn, deps = [], { immediate = true } = {}) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(immediate);
  const callId = useRef(0);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const run = useCallback(async () => {
    const id = ++callId.current;
    setLoading(true);
    setError(null);
    try {
      const result = await fn();
      if (mounted.current && id === callId.current) setData(result);
      return result;
    } catch (e) {
      if (mounted.current && id === callId.current) setError(e);
      return undefined;
    } finally {
      if (mounted.current && id === callId.current) setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    if (immediate) run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [run]);

  return { data, error, loading, reload: run, setData };
}

