import { useEffect, useRef, useState } from "react";

export default function EntertainmentTimer({ minutes, onExpire }) {
  const [remaining, setRemaining] = useState(minutes * 60);
  const intervalRef = useRef(null);

  useEffect(() => {
    setRemaining(minutes * 60);
  }, [minutes]);

  useEffect(() => {
    if (remaining <= 0) {
      onExpire?.();
      return;
    }
    intervalRef.current = setInterval(() => {
      setRemaining((r) => {
        if (r <= 1) {
          clearInterval(intervalRef.current);
          onExpire?.();
          return 0;
        }
        return r - 1;
      });
    }, 1000);
    return () => clearInterval(intervalRef.current);
  }, []);

  const mm = String(Math.floor(remaining / 60)).padStart(2, "0");
  const ss = String(remaining % 60).padStart(2, "0");
  const pct = (remaining / (minutes * 60)) * 100;

  return (
    <div className="entertainment-timer">
      <div className="timer-display">
        🎉 Còn lại: <strong>{mm}:{ss}</strong>
      </div>
      <div className="timer-bar">
        <div className="timer-fill" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
