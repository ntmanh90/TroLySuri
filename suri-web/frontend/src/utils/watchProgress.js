// Lưu điểm xem video bài giảng vào localStorage để bé tiếp tục sau khi reload.
// Khoá theo child:session:videoId; ngày (date) kiểm trong giá trị nên sang ngày
// mới hoặc đổi video coi như không có checkpoint.

export const SAVE_EVERY_SEC = 5; // tần suất lưu (giây)

const PREFIX = "suri:watch";

function _key(child, session, videoId) {
  return `${PREFIX}:${child}:${session}:${videoId}`;
}

function _today() {
  return new Date().toISOString().slice(0, 10);
}

// Trả { position, watched } nếu có checkpoint hợp lệ (đúng ngày, đúng video).
export function read(child, session, videoId) {
  if (!videoId) return null;
  try {
    const raw = localStorage.getItem(_key(child, session, videoId));
    if (!raw) return null;
    const data = JSON.parse(raw);
    if (data.videoId !== videoId || data.date !== _today()) return null;
    return { position: Number(data.position) || 0, watched: Number(data.watched) || 0 };
  } catch {
    return null;
  }
}

export function save(child, session, videoId, position, watched) {
  if (!videoId) return;
  try {
    localStorage.setItem(
      _key(child, session, videoId),
      JSON.stringify({ videoId, position, watched, date: _today() })
    );
  } catch {
    /* noop */
  }
}

export function clear(child, session, videoId) {
  if (!videoId) return;
  try {
    localStorage.removeItem(_key(child, session, videoId));
  } catch {
    /* noop */
  }
}
