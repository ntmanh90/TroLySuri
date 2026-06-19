const SESSION_ICONS = { morning: "🌅", afternoon: "☀️", evening: "🌙" };
const SUBJECT_LABELS = {
  toan: "Toán",
  tieng_viet: "Tiếng Việt",
  tieng_anh: "Tiếng Anh",
  ky_nang: "Kỹ năng",
};

export default function SessionBadge({ session, subjects = [] }) {
  const icon = SESSION_ICONS[session] || "📚";
  const subjectText = subjects.map((s) => SUBJECT_LABELS[s] || s).join(" + ");
  return (
    <div className="session-badge">
      <span className="session-icon">{icon}</span>
      <span className="session-label">{subjectText}</span>
    </div>
  );
}
