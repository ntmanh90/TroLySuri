import { useEffect, useRef, useState } from "react";

function fmt(sec) {
  const m = String(Math.floor(sec / 60)).padStart(2, "0");
  const s = String(sec % 60).padStart(2, "0");
  return `${m}:${s}`;
}

export default function HomeworkStep({ step, ten, voice, onComplete, registerAction }) {
  const total = (step.minutes || 45) * 60;
  const minSec = (step.min_minutes || 0) * 60;

  const startMs = step.started_at ? new Date(step.started_at).getTime() : Date.now();
  const calcElapsed = () => Math.max(0, Math.floor((Date.now() - startMs) / 1000));

  const [elapsed, setElapsed] = useState(calcElapsed());
  const [askMode, setAskMode] = useState(calcElapsed() >= total);
  const readyAnnounced = useRef(false);
  const askAnnounced = useRef(false);

  useEffect(() => {
    const id = setInterval(() => setElapsed(calcElapsed()), 1000);
    return () => clearInterval(id);
  }, []);

  const canConfirm = elapsed >= minSec;

  useEffect(() => {
    if (canConfirm && !readyAnnounced.current && !askMode) {
      readyAnnounced.current = true;
      voice.say("homework_ready", { ten });
    }
    if (elapsed >= total && !askAnnounced.current) {
      askAnnounced.current = true;
      setAskMode(true);
      voice.say("homework_ask", { ten });
    }
  }, [elapsed, canConfirm, askMode, total, voice, ten]);

  // Đăng ký nút hành động lên sidebar
  useEffect(() => {
    if (askMode) {
      registerAction({ buttons: [
        { label: "Rồi 👍", onClick: onComplete, variant: "done" },
        { label: "Chưa 🙋", onClick: () => voice.say("homework_not_yet", { ten }), variant: "secondary" },
      ] });
    } else {
      registerAction({ buttons: [
        { label: "✅ Đã hoàn thành", onClick: onComplete, variant: "done", disabled: !canConfirm },
      ] });
    }
  }, [askMode, canConfirm, onComplete, registerAction, voice, ten]);

  const remain = Math.max(0, total - elapsed);

  return (
    <div className="content-card">
      <div className="step-kicker">✏️ Bài tập</div>
      <h2 className="step-title">{step.label || "Làm bài tập trong vở"}</h2>
      <div className="hw-timer">⏱ {fmt(remain)}</div>
      <p className="step-goal">
        {askMode
          ? (step.prompt || "Con đã làm xong bài tập chưa?")
          : canConfirm
            ? "Làm xong thì bấm nút Đã hoàn thành bên phải nhé!"
            : `Con làm bài tập trong vở nhé. Nút mở sau ${step.min_minutes || 15} phút.`}
      </p>
    </div>
  );
}
