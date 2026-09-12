import { useEffect, useRef, useState } from 'react';

// Observe an element's width. Used by the app top bar to drop telemetry / the
// account label when space runs out (design rule: telemetry yields to search
// and account when the bar gets narrow).
export function useElementWidth() {
  const ref = useRef(null);
  const [width, setWidth] = useState(Infinity);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      for (const e of entries) setWidth(e.contentRect.width);
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, width];
}

