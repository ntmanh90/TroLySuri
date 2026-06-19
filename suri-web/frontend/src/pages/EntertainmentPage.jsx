import { useCallback, useEffect, useRef, useState } from "react";
import { getRandomVideos } from "../api/learningApi";
import { useSpeechSynthesis } from "../hooks/useSpeechSynthesis";
import DiceRoller from "../components/DiceRoller";
import VideoCard from "../components/VideoCard";

const TURN_SECONDS = 15 * 60; // 15 phút
const CHILD_LABELS = { khoi: "Tuấn Khôi", khoa: "Tuấn Khoa" };
const OTHER = { khoi: "khoa", khoa: "khoi" };

// phase: "idle" | "picking" | "watching" | "switching" | "done"

export default function EntertainmentPage({ onHome }) {
  const [phase, setPhase] = useState("idle");
  const [currentChild, setCurrentChild] = useState(null);
  const [turnsDone, setTurnsDone] = useState({ khoi: false, khoa: false });
  const [videos, setVideos] = useState([]);
  const [loadingVideos, setLoadingVideos] = useState(false);
  const [selectedVideo, setSelectedVideo] = useState(null);
  const [remaining, setRemaining] = useState(TURN_SECONDS);
  const timerRef = useRef(null);
  const { speak } = useSpeechSynthesis();

  const stopTimer = () => {
    if (timerRef.current) clearInterval(timerRef.current);
    timerRef.current = null;
  };

  const startTimer = () => {
    stopTimer();
    setRemaining(TURN_SECONDS);
    timerRef.current = setInterval(() => {
      setRemaining((r) => {
        if (r <= 1) {
          clearInterval(timerRef.current);
          timerRef.current = null;
          handleTurnExpired();
          return 0;
        }
        return r - 1;
      });
    }, 1000);
  };

  useEffect(() => () => stopTimer(), []);

  const loadVideos = useCallback(async (child) => {
    setLoadingVideos(true);
    setSelectedVideo(null);
    try {
      const data = await getRandomVideos(child, 12);
      setVideos(data.videos || []);
    } catch {
      setVideos([]);
    } finally {
      setLoadingVideos(false);
    }
  }, []);

  // Khi dice roll xong → bắt đầu lượt picking cho winner
  const handleDiceResult = (winnerLabel) => {
    const child = winnerLabel === CHILD_LABELS.khoi ? "khoi" : "khoa";
    setCurrentChild(child);
    setPhase("picking");
    speak(`${winnerLabel} đi trước!`);
    loadVideos(child);
  };

  // Bé click chọn video
  const handleVideoSelect = (video) => {
    setSelectedVideo(video);
    setPhase("watching");
    startTimer();
  };

  // Xem video khác: random lại 12 video mới
  const handleReroll = () => {
    if (currentChild) loadVideos(currentChild);
  };

  // Hết lượt
  const handleTurnExpired = useCallback(() => {
    setPhase("switching");
  }, []);

  // Sau 3s switching → chuyển sang bé kia hoặc done
  useEffect(() => {
    if (phase !== "switching") return;
    speak(`Hết lượt của ${CHILD_LABELS[currentChild]}!`);
    const next = OTHER[currentChild];
    const alreadyDone = { ...turnsDone, [currentChild]: true };
    setTurnsDone(alreadyDone);

    const t = setTimeout(() => {
      if (alreadyDone[next]) {
        setPhase("done");
      } else {
        setCurrentChild(next);
        setPhase("picking");
        speak(`Đến lượt ${CHILD_LABELS[next]}!`);
        loadVideos(next);
      }
    }, 3000);
    return () => clearTimeout(t);
  }, [phase]);

  // Timer display
  const mm = String(Math.floor(remaining / 60)).padStart(2, "0");
  const ss = String(remaining % 60).padStart(2, "0");
  const pct = (remaining / TURN_SECONDS) * 100;

  return (
    <div className="ent-page">
      {/* ── Top banner ── */}
      <div className="ent-banner">
        <span className="ent-banner-title">🎉 Giờ Giải Trí</span>
        {phase === "watching" && (
          <div className="ent-timer-inline">
            <span className="ent-timer-child">{CHILD_LABELS[currentChild]}</span>
            <span className="ent-timer-time">⏱ {mm}:{ss}</span>
            <div className="ent-timer-bar">
              <div className="ent-timer-fill" style={{ width: `${pct}%` }} />
            </div>
          </div>
        )}
        {phase === "picking" && currentChild && (
          <span className="ent-turn-label">🏆 {CHILD_LABELS[currentChild]} chọn video!</span>
        )}
        {phase === "switching" && (
          <span className="ent-switching-label">⏰ Hết lượt {CHILD_LABELS[currentChild]}!</span>
        )}
        {phase === "done" && (
          <span className="ent-done-label">🎊 Hết giờ giải trí!</span>
        )}
        <button className="btn-home-small" onClick={onHome}>🏠</button>
      </div>

      {/* ── Done screen ── */}
      {phase === "done" && (
        <div className="ent-done-screen">
          <div className="ent-done-icon">🎊</div>
          <h2>Hết giờ giải trí rồi!</h2>
          <p>Hai bé đã xem xong. Hẹn gặp lại ngày mai nhé!</p>
          <button className="btn-primary" onClick={onHome}>🏠 Về trang chủ</button>
        </div>
      )}

      {/* ── Main 2-column layout ── */}
      {phase !== "done" && (
        <div className="ent-body">
          {/* LEFT PANEL */}
          <div className="ent-left">
            {phase === "idle" && (
              <div className="ent-dice-section">
                <p className="ent-dice-hint">Tung xúc xắc để xem ai đi trước!</p>
                <DiceRoller
                  children={[CHILD_LABELS.khoi, CHILD_LABELS.khoa]}
                  onResult={handleDiceResult}
                />
              </div>
            )}

            {(phase === "picking" || phase === "watching" || phase === "switching") && (
              <div className="ent-picker">
                {loadingVideos ? (
                  <div className="ent-loading">Đang tải video... ⏳</div>
                ) : (
                  <>
                    <div className="video-grid">
                      {videos.map((v) => (
                        <VideoCard
                          key={v.item_id}
                          video={v}
                          isPlaying={selectedVideo?.item_id === v.item_id}
                          onClick={handleVideoSelect}
                        />
                      ))}
                    </div>
                    <button
                      className="btn-reroll"
                      onClick={handleReroll}
                      disabled={phase === "switching"}
                    >
                      🔄 Xem video khác
                    </button>
                  </>
                )}
              </div>
            )}
          </div>

          {/* RIGHT PANEL */}
          <div className="ent-right">
            {!selectedVideo || phase === "idle" ? (
              <div className="ent-player-empty">
                <span className="ent-player-empty-icon">📺</span>
                <p>
                  {phase === "idle"
                    ? "Tung xúc xắc để bắt đầu! 🎲"
                    : "Chọn một video bên trái để xem! 👈"}
                </p>
              </div>
            ) : (
              <div className="ent-player-wrap">
                <div className="ent-now-playing">
                  ▶ {selectedVideo.title}
                </div>
                <div className="ent-iframe-wrap">
                  <iframe
                    key={selectedVideo.item_id}
                    src={selectedVideo.embed_src}
                    title={selectedVideo.title}
                    allow="autoplay; encrypted-media"
                    allowFullScreen
                  />
                </div>
                <button
                  className="btn-stop-video"
                  onClick={() => { setSelectedVideo(null); stopTimer(); setPhase("picking"); }}
                >
                  ⏹ Dừng video
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
