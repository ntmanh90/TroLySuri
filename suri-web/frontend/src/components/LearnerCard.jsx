const SUBJECT_LABELS = {
  toan: "Toán",
  tieng_viet: "Tiếng Việt",
  tieng_anh: "Tiếng Anh",
  ky_nang: "Kỹ năng",
};

export default function LearnerCard({ childData, onStart }) {
  if (!childData) return null;
  const { label, grade, subjects_done } = childData;
  const allDone = Object.values(subjects_done).every(Boolean);

  return (
    <div className={`learner-card ${allDone ? "done" : ""}`}>
      <div className="learner-header">
        <span className="learner-name">{label}</span>
        <span className="learner-grade">Lớp {grade}</span>
      </div>
      <div className="learner-subjects">
        {Object.entries(subjects_done).map(([subj, done]) => (
          <div key={subj} className={`subject-row ${done ? "done" : "pending"}`}>
            <span className="subject-icon">{done ? "✅" : "⏳"}</span>
            <span>{SUBJECT_LABELS[subj] || subj}</span>
          </div>
        ))}
      </div>
      {!allDone && (
        <button className="btn-primary" onClick={onStart}>
          Bắt đầu học →
        </button>
      )}
      {allDone && <div className="done-badge">Hoàn thành buổi học! 🌟</div>}
    </div>
  );
}
