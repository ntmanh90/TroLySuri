const SUBJECT_ICON = { toan: "➗", tieng_viet: "📖", tieng_anh: "🔤", ky_nang: "🤝" };
const SUBJECT_LABEL = { toan: "Toán", tieng_viet: "Tiếng Việt", tieng_anh: "Tiếng Anh", ky_nang: "Kỹ năng" };

function meta(step) {
  // Ưu tiên tên bước từ backend (step.label) nếu có; icon vẫn suy từ type/subject
  const m = (() => {
    switch (step.type) {
      case "lesson":
        return { icon: SUBJECT_ICON[step.subject] || "📚", label: SUBJECT_LABEL[step.subject] || "Bài học" };
      case "homework":
        return { icon: "✏️", label: "Bài tập" };
      case "break":
        return { icon: "☕", label: "Nghỉ" };
      case "entertainment":
        return { icon: "🎉", label: "Giải trí" };
      case "reading":
        return { icon: "📕", label: "Đọc sách" };
      default:
        return { icon: "⭐", label: "" };
    }
  })();
  if (step.label) m.label = step.label;
  return m;
}

// steps: mảng bước của buổi hiện tại; currentIndex: bước đang làm
export default function SessionProgress({ steps = [], currentIndex = 0, vertical = false }) {
  if (!steps.length) return null;
  return (
    <div className={`session-progress ${vertical ? "vertical" : ""}`}>
      {steps.map((step, i) => {
        const m = meta(step);
        const state = i < currentIndex ? "done" : i === currentIndex ? "current" : "upcoming";
        const badge = state === "done" ? "✅" : state === "current" ? "▶" : "";
        return (
          <div key={i} className={`sp-chip ${state}`}>
            <span className="sp-icon">{m.icon}</span>
            <span className="sp-label">{m.label}</span>
            {badge && <span className="sp-badge">{badge}</span>}
          </div>
        );
      })}
    </div>
  );
}
