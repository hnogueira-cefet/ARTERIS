import { useEffect } from 'react';

export default function Toast({ message, type = 'ok', onDismiss, duration = 3000 }) {
  useEffect(() => {
    if (!message) return;
    const t = setTimeout(() => onDismiss?.(), duration);
    return () => clearTimeout(t);
  }, [message, duration, onDismiss]);

  if (!message) return null;

  return <div className={`toast ${type}`}>{message}</div>;
}
