import { useCallback, useEffect, useRef, useState } from "react";
import YouTubePlayer from "../YouTubePlayer";
import { postStepStart } from "../../api/learningApi";
import * as wp from "../../utils/watchProgress";

export default function LessonStep({ step, child, ten, voice, onComplete, registerAction }) {
  const video = step.video || {};
  const mon = step.subject_label || "";
  const session = step.session;

  // Có điểm xem dở (đúng ngày, đúng video) → vào thẳng video, tua tới chỗ cũ.
  const resumeRef = useRef(wp.read(child, session, video.video_id));
  const [playing, setPlaying] = useState(!!resumeRef.current);

  const start = useCallback(async () => {
    try { await postStepStart(child); } catch { /* noop */ }
    voice.say("lesson_start", { ten, mon });
    setPlaying(true);
  }, [child, ten, mon, voice]);

  const finish = useCallback(() => {
    wp.clear(child, session, video.video_id);
    voice.say("lesson_done", { ten, mon });
    onComplete();
  }, [child, session, video.video_id, ten, mon, voice, onComplete]);

  // Video kết thúc nhưng bé chưa xem đủ 90% (tua tới cuối) → không tính, cho xem lại
  const handleIncomplete = useCallback(() => {
    wp.clear(child, session, video.video_id);
    resumeRef.current = null;
    voice.say("lesson_incomplete", { ten });
    setPlaying(false);
  }, [child, session, video.video_id, ten, voice]);

  const handleProgress = useCallback((pos, watched) => {
    wp.save(child, session, video.video_id, pos, watched);
  }, [child, session, video.video_id]);

  useEffect(() => {
    if (!playing) {
      registerAction({ buttons: [{ label: "▶️ Học thôi", onClick: start, variant: "start" }] });
    } else if (!video.video_id) {
      registerAction({ buttons: [{ label: "✅ Mình xem xong rồi", onClick: finish, variant: "done" }] });
    } else {
      registerAction({ buttons: [] }); // có video → tự xong khi xem hết
    }
  }, [playing, video.video_id, start, finish, registerAction]);

  if (!playing) {
    return (
      <div className="content-card">
        <div className="step-kicker">📚 {mon}</div>
        <h2 className="step-title">{video.topic_name || "Bài học"}</h2>
        {video.learning_goal && <p className="step-goal">{video.learning_goal}</p>}
      </div>
    );
  }

  return (
    <div className="content-video">
      {video.video_id ? (
        <YouTubePlayer
          videoId={video.video_id}
          onEnded={finish}
          onIncomplete={handleIncomplete}
          startPosition={resumeRef.current?.position || 0}
          initialWatched={resumeRef.current?.watched || 0}
          onProgress={handleProgress}
        />
      ) : (
        <div className="yt-player-wrap">
          <iframe
            className="yt-player"
            src={video.embed_url || video.video_url}
            title={video.topic_name || "video"}
            allow="autoplay; encrypted-media"
            allowFullScreen
          />
        </div>
      )}
    </div>
  );
}
