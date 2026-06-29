import { useEffect, useRef, useState } from "react";

function fmt(sec) {
  const m = String(Math.floor(sec / 60)).padStart(2, "0");
  const s = String(sec % 60).padStart(2, "0");
  return `${m}:${s}`;
}

export default function BreakStep({ step, onComplete, registerAction }) {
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
    registerAction({ buttons: [{ label: "✅ Nghỉ xong", onClick: onComplete, variant: "done" }] });
  }, [onComplete, registerAction]);

  return (
    <div className="content-card">
      <div className="step-kicker">☕ Giờ nghỉ</div>
      <h2 className="step-title">{step.label || "Nghỉ một chút"}</h2>
      <div className="reading-emoji">🧘</div>
      <p className="step-goal">Con nghỉ ngơi, uống nước cho khỏe rồi mình làm bài tập nhé!</p>
      <div className="hw-timer">⏱ {fmt(remaining)}</div>
    </div>
  );
}
