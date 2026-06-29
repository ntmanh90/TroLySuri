import { useEffect, useRef, useState } from "react";

function fmt(sec) {
  const m = String(Math.floor(sec / 60)).padStart(2, "0");
  const s = String(sec % 60).padStart(2, "0");
  return `${m}:${s}`;
}

export default function ReadingStep({ step, onComplete, registerAction }) {
  const total = (step.minutes || 15) * 60;
  const startMs = step.started_at ? new Date(step.started_at).getTime() : Date.now();
  const calcRemaining = () => Math.max(0, total - Math.floor((Date.now() - startMs) / 1000));

  const [remaining, setRemaining] = useState(calcRemaining());
  const endedRef = useRef(false);

  useEffect(() => {
    const id = setInterval(() => setRemaining(calcRemaining()), 1000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (remaining === 0 && !endedRef.current) {
      endedRef.current = true;
      onComplete();
    }
  }, [remaining, onComplete]);

  useEffect(() => {
    registerAction({ buttons: [{ label: "✅ Đọc xong rồi", onClick: onComplete, variant: "done" }] });
  }, [onComplete, registerAction]);

  return (
    <div className="content-card">
      <div className="step-kicker">📖 Đọc sách</div>
      <h2 className="step-title">{step.label || "Giờ đọc sách"}</h2>
      <div className="reading-emoji">📚</div>
      <div className="hw-timer">⏱ {fmt(remaining)}</div>
    </div>
  );
}
