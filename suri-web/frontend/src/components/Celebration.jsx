import { useEffect } from "react";

const CONFETTI = ["🎉", "🎊", "⭐", "🌟", "✨", "🎈", "💫", "🏆"];

// Overlay chúc mừng khi học xong buổi. Tự đóng sau ~5s hoặc khi bấm nút.
export default function Celebration({ onClose }) {
  useEffect(() => {
    const t = setTimeout(onClose, 5000);
    return () => clearTimeout(t);
  }, [onClose]);

  return (
    <div className="celebrate-overlay" onClick={onClose}>
      <div className="celebrate-confetti">
        {Array.from({ length: 18 }).map((_, i) => (
          <span
            key={i}
            className="confetti-piece"
            style={{ left: `${(i * 5.5) % 100}%`, animationDelay: `${(i % 6) * 0.25}s` }}
          >
            {CONFETTI[i % CONFETTI.length]}
          </span>
        ))}
      </div>
      <div className="celebrate-dancers">
        <span className="dancer d1">💃</span>
        <span className="dancer d2">🕺</span>
        <span className="dancer d3">🎉</span>
      </div>
      <h1 className="celebrate-title">Hoàn thành bài học!<br />Giỏi quá! 🌟</h1>
      <button className="btn-huge btn-start celebrate-btn" onClick={onClose}>Chơi thôi! 🎉</button>
    </div>
  );
}
