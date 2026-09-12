import React, { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react';
import { Toast, ToastStack } from '../components/index.js';

// App-wide toast — vì đây là bản demo không có backend, mọi hành động "ghi" chỉ
// phản hồi bằng toast (hoặc dialog xác nhận trước đó).
const ToastCtx = createContext(() => {});

export function useToast() {
  return useContext(ToastCtx);
}

export function ToastProvider({ children }) {
  const [items, setItems] = useState([]);
  const seq = useRef(0);

  const remove = useCallback((id) => setItems((s) => s.filter((t) => t.id !== id)), []);

  const push = useCallback(
    ({ tone = 'success', title, body, timeout = 4200 }) => {
      const id = ++seq.current;
      setItems((s) => s.concat([{ id, tone, title, body }]));
      if (timeout) setTimeout(() => remove(id), timeout);
    },
    [remove],
  );

  const value = useMemo(() => push, [push]);

  return (
    <ToastCtx.Provider value={value}>
      {children}
      {items.length > 0 && (
        <ToastStack position="bottom-right">
          {items.map((t) => (
            <Toast key={t.id} tone={t.tone} title={t.title} onDismiss={() => remove(t.id)}>
              {t.body}
            </Toast>
          ))}
        </ToastStack>
      )}
    </ToastCtx.Provider>
  );
}

