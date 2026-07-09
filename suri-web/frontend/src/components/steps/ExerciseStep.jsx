import { useCallback, useEffect, useRef, useState } from "react";

// Bước "bài tập": hiển thị lần lượt các bài tập của bài hôm nay (ảnh + chữ),
// Suri đọc tiêu đề + nội dung cho bé nghe.
export default function ExerciseStep({ step, voice, onComplete, registerAction }) {
  const exercises = step.exercises || [];
  const [i, setI] = useState(0);
  const cur = exercises[i];

  const voiceRef = useRef(voice);
  voiceRef.current = voice;
  const spokenRef = useRef(-1);

  // Đọc to tiêu đề + nội dung mỗi khi sang bài tập mới
  useEffect(() => {
    if (!cur || spokenRef.current === i) return;
    spokenRef.current = i;
    const text = [cur.title, cur.content].filter(Boolean).join(". ");
    if (text) voiceRef.current.sayText(text);
  }, [i, cur]);

  const next = useCallback(() => {
    setI((prev) => {
      if (prev + 1 < exercises.length) return prev + 1;
      onComplete();
      return prev;
    });
  }, [exercises.length, onComplete]);

  // Nút điều khiển ở sidebar
  useEffect(() => {
    if (exercises.length === 0) {
      registerAction({ buttons: [{ label: "✅ Xong rồi", onClick: onComplete, variant: "done" }] });
      return;
    }
    const last = i + 1 >= exercises.length;
    registerAction({
      buttons: [
        { label: "🔁 Nghe lại", onClick: () => voiceRef.current.replay(), variant: "secondary" },
        { label: last ? "✅ Làm xong rồi" : "➡ Bài tập tiếp", onClick: next, variant: "done" },
      ],
    });
  }, [i, exercises.length, registerAction, next, onComplete]);

  if (exercises.length === 0) {
    return (
      <div className="content-card">
        <div className="ent-done-icon">📝</div>
        <h2 className="step-title">Bài này chưa có bài tập nào</h2>
      </div>
    );
  }

  return (
    <div className="content-card exercise-step">
      <div className="step-kicker">📝 Bài tập {cur.number}/{exercises.length}</div>
      {cur.title && <h2 className="step-title">{cur.title}</h2>}
      {cur.image && <img className="exercise-image" src={cur.image} alt={cur.title || "bài tập"} />}
      {cur.content && <p className="exercise-content">{cur.content}</p>}
    </div>
  );
}
