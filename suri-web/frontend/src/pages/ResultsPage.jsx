import { useSpeechSynthesis } from "../hooks/useSpeechSynthesis";

const CHILD_LABELS = { khoi: "Tuấn Khôi", khoa: "Tuấn Khoa" };
const SUBJECT_LABELS = {
  toan: "Toán",
  tieng_viet: "Tiếng Việt",
  tieng_anh: "Tiếng Anh",
  ky_nang: "Kỹ năng",
};

export default function ResultsPage({ result, child, subject, onHome, onEntertainment, onContinue }) {
  const { speak } = useSpeechSynthesis();
  const { correct, total, passed_session, passed_topic, entertainment_unlocked, entertainment_minutes } = result;

  const pct = Math.round((correct / total) * 100);
  const msg = passed_session
    ? `Xuất sắc! ${CHILD_LABELS[child]} làm đúng ${correct} trên ${total} câu!`
    : `${CHILD_LABELS[child]} làm đúng ${correct} trên ${total} câu. Cố lên nhé!`;

  const handleSpeak = () => speak(msg);

  return (
    <div className="results-page">
      <div className="results-card">
        <h2>{CHILD_LABELS[child]} — {SUBJECT_LABELS[subject]}</h2>

        <div className="score-circle">
          <span className="score-num">{correct}/{total}</span>
          <span className="score-pct">{pct}%</span>
        </div>

        {passed_session && <div className="badge-session">✅ Hoàn thành buổi học!</div>}
        {passed_topic && <div className="badge-topic">🌟 Qua chủ đề mới!</div>}

        <p className="result-msg">{msg}</p>
        <button className="btn-speak" onClick={handleSpeak}>🔊 Đọc lại</button>

        <div className="result-actions">
          {entertainment_unlocked ? (
            <button className="btn-entertainment" onClick={onEntertainment}>
              🎉 Mở giải trí {entertainment_minutes ? `(${entertainment_minutes} phút)` : ""}
            </button>
          ) : (
            <button className="btn-secondary" onClick={onContinue}>
              Tiếp tục học bé còn lại →
            </button>
          )}
          <button className="btn-home" onClick={onHome}>🏠 Về trang chủ</button>
        </div>
      </div>
    </div>
  );
}
