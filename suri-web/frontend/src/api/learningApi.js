const BASE = "";

async function get(path) {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`GET ${path} → ${res.status}`);
  return res.json();
}

async function post(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`POST ${path} → ${res.status}`);
  return res.json();
}

async function del(path) {
  const res = await fetch(`${BASE}${path}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`DELETE ${path} → ${res.status}`);
  return res.json();
}

// ── Dashboard ──
export const getDashboard = () => get("/api/dashboard");

// ── Step engine ──
export const getStepCurrent = (child) => get(`/api/step/current/${child}`);
export const postStepStart = (child) => post("/api/step/start", { child });
export const postStepComplete = (child) => post("/api/step/complete", { child });

// ── Lessons / lesson plan ──
export const getLessons = (child, subject) => get(`/api/lessons/${child}/${subject}`);
export const postLessonPlan = (child, subject, number) =>
  post("/api/lesson-plan", { child, subject, number });

// ── Schedule / voice ──
export const getSchedule = () => get("/api/schedule");
export const saveSchedule = (schedule) => post("/api/schedule", schedule);
export const getVoiceScripts = () => get("/api/voice-scripts");

// ── Reminders ──
export const getReminders = () => get("/api/reminders");
export const saveReminders = (sessions) => post("/api/reminders", { sessions });
export const getCurrentReminder = (child) => get(`/api/remind/current/${child}`);
export const postRemindAck = (child, session, caseName) =>
  post("/api/remind/ack", { child, session, case: caseName });

// ── Entertainment ──
export const getEntertainmentStatus = (child) => get(`/api/entertainment/status/${child}`);
export const getRandomVideos = (child, count = 12) =>
  get(`/api/entertainment/random-videos/${child}?count=${count}`);
export const getMusicVideos = () => get("/api/entertainment/music");

// ── Entertainment topics (kho do bố/mẹ tạo) ──
// Admin: theo từng ngăn (khoi/khoa/all). Bé xem: getEntBrowse (gộp chung + riêng).
export const getEntTopics = (bucket) => get(`/api/entertainment/topics/${bucket}`);
export const getEntBrowse = (child) => get(`/api/entertainment/browse/${child}`);
export const deleteEntTopic = (child, topicId) =>
  del(`/api/entertainment/topics/${child}/${topicId}`);
export const addEntVideo = (child, topicId, url) =>
  post(`/api/entertainment/topics/${child}/${topicId}/videos`, { url });
export const deleteEntVideo = (child, topicId, videoId) =>
  del(`/api/entertainment/topics/${child}/${topicId}/videos/${videoId}`);
export const postEntVoiceSelect = (child, payload) =>
  post("/api/entertainment/voice-select", { child, ...payload });

// Tạo chủ đề: multipart (tên + ảnh tải lên). Không tự set Content-Type để
// trình duyệt tự thêm boundary.
export const createEntTopic = (child, name, imageFile) => {
  const fd = new FormData();
  fd.append("name", name);
  if (imageFile) fd.append("image", imageFile);
  return fetch(`${BASE}/api/entertainment/topics/${child}`, { method: "POST", body: fd })
    .then((res) => {
      if (!res.ok) throw new Error(`POST topics → ${res.status}`);
      return res.json();
    });
};
