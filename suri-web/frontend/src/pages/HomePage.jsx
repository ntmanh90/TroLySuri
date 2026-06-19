import { useEffect } from "react";
import { useSession } from "../hooks/useSession";
import SessionBadge from "../components/SessionBadge";
import LearnerCard from "../components/LearnerCard";

export default function HomePage({ onStartLearning, onOpenEntertainment }) {
  const { session, loading, error, refresh } = useSession();

  useEffect(() => {
    refresh();
  }, [refresh]);

  if (loading) return <div className="center-msg">Đang tải...</div>;
  if (error) return <div className="center-msg error">Lỗi: {error}</div>;
  if (!session) return null;

  const { khoi, khoa, subjects, entertainment_unlocked, entertainment_minutes, is_after_cutoff } = session;

  // Find next undone subject for a child in this session
  const nextSubject = (childData) => {
    for (const [subj, done] of Object.entries(childData.subjects_done)) {
      if (!done) return subj;
    }
    return null;
  };

  return (
    <div className="home-page">
      <header className="home-header">
        <h1 className="logo">🌟 SURI</h1>
        <p className="tagline">Học vui — Vui học</p>
        <SessionBadge session={session.session} subjects={subjects} />
      </header>

      <div className="learner-cards">
        <LearnerCard
          childData={khoi}
          onStart={() => {
            const subj = nextSubject(khoi);
            if (subj) onStartLearning("khoi", subj);
          }}
        />
        <LearnerCard
          childData={khoa}
          onStart={() => {
            const subj = nextSubject(khoa);
            if (subj) onStartLearning("khoa", subj);
          }}
        />
      </div>

      <div className="entertainment-section">
        {entertainment_unlocked ? (
          <button className="btn-entertainment" onClick={onOpenEntertainment}>
            🎉 Mở giải trí{entertainment_minutes ? ` (${entertainment_minutes} phút)` : ""}
          </button>
        ) : (
          <div className="entertainment-locked">
            🔒 Giải trí mở sau khi hai bé hoàn thành bài học
            {is_after_cutoff && <p className="cutoff-note">Sau giờ học chỉ nghe nhạc thôi nhé.</p>}
          </div>
        )}
      </div>

      <button className="btn-refresh" onClick={refresh}>↻ Cập nhật</button>
    </div>
  );
}
