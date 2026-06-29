import { useEffect, useRef } from "react";
import { SAVE_EVERY_SEC } from "../utils/watchProgress";

// Tải YouTube IFrame API một lần
let _apiPromise = null;
function loadYouTubeApi() {
  if (window.YT && window.YT.Player) return Promise.resolve(window.YT);
  if (_apiPromise) return _apiPromise;
  _apiPromise = new Promise((resolve) => {
    const tag = document.createElement("script");
    tag.src = "https://www.youtube.com/iframe_api";
    document.head.appendChild(tag);
    const prev = window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady = () => {
      if (prev) prev();
      resolve(window.YT);
    };
  });
  return _apiPromise;
}

const COMPLETE_RATIO = 0.9; // phải xem >= 90% thời lượng mới tính hoàn thành

// Player 1 video. Gọi onEnded khi xem hết HỢP LỆ (>=90% thời lượng thật),
// gọi onIncomplete nếu video kết thúc nhưng bé tua/chưa xem đủ (chống tua tới cuối).
// startPosition: tua tới giây này khi tải (tiếp tục sau reload).
// initialWatched: seed số giây đã xem (giữ tiến độ chống-gian-lận khi reload).
// onProgress(position, watched): gọi định kỳ để lưu checkpoint.
export default function YouTubePlayer({
  videoId, onEnded, onIncomplete, startPosition = 0, initialWatched = 0, onProgress,
}) {
  const hostRef = useRef(null);
  const playerRef = useRef(null);
  const endedRef = useRef(false);
  const watchedRef = useRef(0);     // số giây thực sự đã xem (cộng dồn, bỏ phần tua)
  const lastTimeRef = useRef(0);
  const playingRef = useRef(false);
  const onEndedRef = useRef(onEnded);
  const onIncompleteRef = useRef(onIncomplete);
  const onProgressRef = useRef(onProgress);
  const initialWatchedRef = useRef(initialWatched);
  onEndedRef.current = onEnded;
  onIncompleteRef.current = onIncomplete;
  onProgressRef.current = onProgress;
  initialWatchedRef.current = initialWatched;

  useEffect(() => {
    let cancelled = false;
    let tick = null;
    let sinceSave = 0;
    endedRef.current = false;
    watchedRef.current = initialWatchedRef.current || 0;  // tiếp tục cộng dồn sau reload
    lastTimeRef.current = 0;
    playingRef.current = false;

    const reportProgress = () => {
      const p = playerRef.current;
      if (p && p.getCurrentTime && onProgressRef.current) {
        onProgressRef.current(p.getCurrentTime(), watchedRef.current);
      }
    };

    loadYouTubeApi().then((YT) => {
      if (cancelled || !hostRef.current) return;
      playerRef.current = new YT.Player(hostRef.current, {
        videoId,
        playerVars: {
          autoplay: 1, rel: 0, modestbranding: 1,
          start: Math.floor(startPosition) || 0,   // tua tới chỗ đang xem dở
        },
        events: {
          onStateChange: (e) => {
            const p = playerRef.current;
            if (e.data === YT.PlayerState.PLAYING) {
              playingRef.current = true;
              // đặt lại mốc để không tính khoảng tua/dừng trước đó
              lastTimeRef.current = p.getCurrentTime();
            } else if (e.data === YT.PlayerState.PAUSED || e.data === YT.PlayerState.BUFFERING) {
              playingRef.current = false;
            } else if (e.data === YT.PlayerState.ENDED && !endedRef.current) {
              endedRef.current = true;
              const dur = p.getDuration() || 0;
              const ratio = dur > 0 ? watchedRef.current / dur : 1;
              if (ratio >= COMPLETE_RATIO) {
                onEndedRef.current && onEndedRef.current();
              } else {
                onIncompleteRef.current && onIncompleteRef.current();
              }
            }
          },
        },
      });
    });

    // Đo thời gian xem thật: mỗi giây cộng phần tiến tự nhiên, bỏ qua cú tua.
    // Cứ SAVE_EVERY_SEC giây lưu checkpoint (vị trí + giây đã xem).
    tick = setInterval(() => {
      const p = playerRef.current;
      if (!p || !playingRef.current || !p.getCurrentTime) return;
      const t = p.getCurrentTime();
      const delta = t - lastTimeRef.current;
      if (delta > 0 && delta < 2) watchedRef.current += delta; // tua sẽ tạo delta lớn → bỏ
      lastTimeRef.current = t;
      if (++sinceSave >= SAVE_EVERY_SEC) { sinceSave = 0; reportProgress(); }
    }, 1000);

    return () => {
      cancelled = true;
      if (tick) clearInterval(tick);
      reportProgress();  // chốt mốc cuối trước khi rời (unmount/đổi video)
      try { playerRef.current && playerRef.current.destroy(); } catch { /* noop */ }
      playerRef.current = null;
    };
  }, [videoId]);

  return (
    <div className="yt-player-wrap">
      <div ref={hostRef} className="yt-player" />
    </div>
  );
}
