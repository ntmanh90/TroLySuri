import { useEffect, useState } from "react";
import { getCurrentTopic, postLessonWatched } from "../api/learningApi";
import { useSpeechSynthesis } from "../hooks/useSpeechSynthesis";

const SUBJECT_LABELS = {
  toan: "Toán",
  tieng_viet: "Tiếng Việt",
  tieng_anh: "Tiếng Anh",
  ky_nang: "Kỹ năng giao tiếp",
};

const CHILD_CONFIG = {
  khoi: { label: "Tuấn Khôi", emoji: "👦", colorClass: "child-khoi" },
  khoa: { label: "Tuấn Khoa", emoji: "👧", colorClass: "child-khoa" },
};

export default function LearningPage({ child, subject, onDone, onBack }) {
  const [topic, setTopic] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [videoError, setVideoError] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);
  const { speak } = useSpeechSynthesis();

  const cfg = CHILD_CONFIG[child] || CHILD_CONFIG.khoi;

  useEffect(() => {
    setLoading(true);
    setError(null);
    setVideoError(false);
    setResult(null);
    getCurrentTopic(child, subject)
      .then(setTopic)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [child, subject]);

  const handleWatched = async () => {
    if (!topic || submitting) return;
    setSubmitting(true);
    try {
      const res = await postLessonWatched(child, subject, topic.topic_id);
      setResult(res);
      if (res.entertainment_unlocked) {
        speak("Xuất sắc! Hai bé đã hoàn thành bài học. Giờ giải trí bắt đầu!");
      } else {
        speak(`${cfg.label} đã xem xong bài học!`);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <div className="center-msg">Đang tải bài học...</div>;
  if (error)
    return (
      <div className="center-msg error">
        Lỗi: {error}
        <br />
        <button className="btn-back" onClick={onBack} style={{ marginTop: 12 }}>← Quay lại</button>
      </div>
    );
  if (!topic) return null;

  const embedSrc = topic.video_id
    ? `https://www.youtube.com/embed/${topic.video_id}?autoplay=1`
    : topic.embed_url || null;

  // ── Màn hình xem xong ───────────────────────────────────────────────────────
  if (result) {
    return (
      <div className="learn-page">
        <div className={`learn-header ${cfg.colorClass}`}>
          <span className="learn-child-emoji">{cfg.emoji}</span>
          <span className="learn-child-name">{cfg.label}</span>
          <span className="learn-subject-tag">{SUBJECT_LABELS[subject]}</span>
        </div>

        <div className="watched-result">
          <div className="watched-checkmark">✅</div>
          <h2 className="watched-congrats">Xem xong rồi!</h2>
          <p className="watched-topic">{topic.topic_name}</p>

          {result.entertainment_unlocked ? (
            <div className="unlock-notice">
              🎉 Hai bé đã hoàn thành bài học!
              {result.entertainment_minutes && (
                <span> Có <strong>{result.entertainment_minutes} phút</strong> giải trí.</span>
              )}
            </div>
          ) : (
            <div className="continue-notice">
              Bé còn lại chưa xem xong — tiếp tục nhé!
            </div>
          )}

          <div className="watched-actions">
            {result.entertainment_unlocked && (
              <button className="btn-entertainment" onClick={() => onDone({ goEntertainment: true })}>
                🎉 Vào giải trí ngay!
              </button>
            )}
            <button className="btn-home" onClick={() => onDone({ goEntertainment: false })}>
              🏠 Về trang chủ
            </button>
          </div>
        </div>
      </div>
    );
  }

  // ── Màn hình xem video ──────────────────────────────────────────────────────
  return (
    <div className="learn-page">
      <div className={`learn-header ${cfg.colorClass}`}>
        <button className="btn-back-learn" onClick={onBack}>←</button>
        <span className="learn-child-emoji">{cfg.emoji}</span>
        <span className="learn-child-name">{cfg.label}</span>
        <span className="learn-subject-tag">{SUBJECT_LABELS[subject]}</span>
        <span className="learn-progress-tag">{topic.index + 1} / {topic.total}</span>
      </div>

      <div className="learn-topic-card">
        <h2 className="learn-topic-name">{topic.topic_name}</h2>
        {topic.learning_goal && (
          <p className="learn-goal">🎯 {topic.learning_goal}</p>
        )}
      </div>

      <div className="learn-video-wrap">
        {!embedSrc || videoError ? (
          <div className="video-error">
            Video này không xem được, bạn hãy chọn video khác.
          </div>
        ) : (
          <iframe
            src={embedSrc}
            title={topic.topic_name}
            allow="autoplay; encrypted-media"
            allowFullScreen
            onError={() => setVideoError(true)}
          />
        )}
      </div>

      <button
        className={`btn-watched-big ${cfg.colorClass}`}
        onClick={handleWatched}
        disabled={submitting}
      >
        {submitting ? "Đang lưu..." : "✅  Xem xong rồi!"}
      </button>
    </div>
  );
}
