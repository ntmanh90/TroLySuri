import { useCallback, useEffect, useRef, useState } from "react";
import { getEntBrowse, postEntVoiceSelect, recordEntView } from "../../api/learningApi";
import { useSpeechRecognition } from "../../hooks/useSpeechRecognition";
import VideoCard from "../VideoCard";
import TopicTab from "../TopicTab";

function fmt(sec) {
  const m = String(Math.floor(sec / 60)).padStart(2, "0");
  const s = String(sec % 60).padStart(2, "0");
  return `${m}:${s}`;
}

const embedSrc = (youtubeId) =>
  youtubeId ? `https://www.youtube.com/embed/${youtubeId}?autoplay=1` : "";

const lastTabKey = (child) => `suri.ent.lastTab.${child}`;

export default function EntertainmentStep({ step, child, ten, voice, onComplete, registerAction }) {
  const totalSec = (step.minutes || 30) * 60;

  const initialRemain = (() => {
    if (!step.started_at) return totalSec;
    const elapsed = Math.floor((Date.now() - new Date(step.started_at).getTime()) / 1000);
    return Math.max(0, totalSec - elapsed);
  })();

  const [remaining, setRemaining] = useState(initialRemain);
  const [topics, setTopics] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTopicId, setActiveTopicId] = useState(null); // tab đang chọn
  const [selected, setSelected] = useState(null);           // video đang phát
  const warned = useRef(false);
  const endedRef = useRef(false);

  const { isListening, isSupported, start, stop } = useSpeechRecognition();

  const activeTopic = topics.find((t) => t.id === activeTopicId) || null;

  // ── Tải kho chủ đề của bé, tự active tab trước đó (hoặc tab đầu) ──
  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const data = await getEntBrowse(child);
        const list = data.topics || [];
        setTopics(list);
        const saved = localStorage.getItem(lastTabKey(child));
        const initial =
          (saved && list.find((t) => t.id === saved)?.id) || list[0]?.id || null;
        setActiveTopicId(initial);
      } catch {
        setTopics([]);
        setActiveTopicId(null);
      } finally {
        setLoading(false);
      }
    })();
  }, [child]);

  // ── Điều hướng ──
  const selectTab = useCallback(
    (topicId) => {
      setActiveTopicId(topicId);
      setSelected(null);
      try {
        localStorage.setItem(lastTabKey(child), topicId);
      } catch { /* noop */ }
    },
    [child]
  );

  const playVideo = useCallback((video) => {
    setSelected(video);
    const topic = ctx.current.activeTopic;
    if (topic && video?.id) recordEntView(topic.id, video.id).catch(() => { /* không chặn xem video */ });
  }, []);
  const backToList = useCallback(() => setSelected(null), []);

  // Nút "Chọn video khác" trên sidebar khi đang xem 1 video
  useEffect(() => {
    if (selected) {
      registerAction({ buttons: [{ label: "⬅ Chọn video khác", onClick: backToList, variant: "secondary" }] });
    } else {
      registerAction({ buttons: [] });
    }
  }, [selected, registerAction, backToList]);

  // ── Đồng hồ đếm ngược (giữ nguyên logic cũ) ──
  useEffect(() => {
    const id = setInterval(() => setRemaining((r) => Math.max(0, r - 1)), 1000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (remaining <= 5 * 60 && remaining > 0 && !warned.current) {
      warned.current = true;
      voice.say("entertainment_warn", { ten });
    }
    if (remaining === 0 && !endedRef.current) {
      endedRef.current = true;
      voice.say("entertainment_end", { ten });
      setTimeout(onComplete, 1500);
    }
  }, [remaining, voice, ten, onComplete]);

  // ── Giữ Space để nói → Claude chọn video trong tab đang mở ──
  // Refs để handler (gắn 1 lần) luôn đọc được trạng thái mới nhất.
  const ctx = useRef({});
  ctx.current = { activeTopic, playVideo };

  const handleVoice = useCallback(async (text) => {
    const c = ctx.current;
    if (!text || !c.activeTopic) return;
    let res;
    try {
      res = await postEntVoiceSelect(child, { level: "videos", topic_id: c.activeTopic.id, text });
    } catch {
      voice.sayText("Suri chưa nghe được, con thử lại nhé.");
      return;
    }
    if (res.text) voice.sayText(res.text);

    if (res.action === "select" && res.target_id) {
      const v = c.activeTopic?.videos?.find((x) => x.id === res.target_id);
      if (v) c.playVideo(v);
    }
  }, [child, voice]);

  useEffect(() => {
    if (!isSupported) return;
    let active = false;  // đang giữ space để nói
    const onKeyDown = (e) => {
      if (e.code !== "Space" || e.repeat) return;
      const tag = e.target?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA") return;
      e.preventDefault();
      if (active) return;
      active = true;
      start();
    };
    const onKeyUp = (e) => {
      if (e.code !== "Space" || !active) return;
      e.preventDefault();
      active = false;
      const text = stop();
      handleVoice(text);
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
    };
  }, [isSupported, start, stop, handleVoice]);

  if (remaining === 0) {
    return (
      <div className="content-card">
        <div className="ent-done-icon">⏰</div>
        <h2 className="step-title">Hết giờ chơi rồi!</h2>
      </div>
    );
  }

  return (
    <div className="ent-step">
      <div className="ent-banner">
        <span className="ent-banner-title">
          🎉 Giờ giải trí
          {activeTopic ? ` · ${activeTopic.number}. ${activeTopic.name}` : ""}
        </span>
        <span className="ent-timer-time">⏱ {fmt(remaining)}</span>
      </div>

      {isSupported && (
        <div className={`ent-voice-hint ${isListening ? "listening" : ""}`}>
          {isListening ? "🎤 Suri đang nghe... (nhả phím để chọn)" : "🎙️ Giữ phím SPACE rồi nói tên hoặc số để chọn"}
        </div>
      )}

      {loading ? (
        <div className="ent-loading">Đang tải chủ đề... ⏳</div>
      ) : topics.length === 0 ? (
        <div className="ent-player-empty">
          <span className="ent-player-empty-icon">🎬</span>
          <p>Chưa có chủ đề nào. Bố/mẹ vào trang Quản lý để thêm nhé!</p>
        </div>
      ) : (
        <>
          {/* Tabs chuyên mục nằm ngang */}
          <div className="ent-tabs">
            {topics.map((t) => (
              <TopicTab
                key={t.id}
                topic={t}
                active={t.id === activeTopicId}
                onClick={selectTab}
              />
            ))}
          </div>

          {/* Vùng dưới: xem 1 video (toàn khung) hoặc danh sách video của tab */}
          {selected ? (
            <div className="ent-player-wrap">
              <div className="ent-iframe-wrap">
                <iframe
                  key={selected.id}
                  src={embedSrc(selected.youtube_id)}
                  title={selected.title}
                  allow="autoplay; encrypted-media"
                  allowFullScreen
                />
              </div>
            </div>
          ) : (activeTopic?.videos || []).length === 0 ? (
            <div className="ent-loading">Chủ đề này chưa có video.</div>
          ) : (
            <div className="video-grid">
              {activeTopic.videos.map((v) => (
                <VideoCard
                  key={v.id}
                  video={{ ...v, thumbnail_id: v.youtube_id }}
                  number={v.number}
                  isPlaying={selected?.id === v.id}
                  onClick={() => playVideo(v)}
                />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
