const BASE = "";

// Một người học duy nhất (khớp LEARNER_ID ở backend).
export const LEARNER = "be";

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

async function put(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`PUT ${path} → ${res.status}`);
  return res.json();
}

async function sendForm(path, fd, method = "POST") {
  const res = await fetch(`${BASE}${path}`, { method, body: fd });
  if (!res.ok) throw new Error(`${method} ${path} → ${res.status}`);
  return res.json();
}

async function del(path) {
  const res = await fetch(`${BASE}${path}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`DELETE ${path} → ${res.status}`);
  return res.json();
}

// ── Dashboard ──
export const getDashboard = () => get("/api/dashboard");

// ── Nhật ký hệ thống ──
export const getSystemLog = () => get("/api/system-log");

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

// ── Reminders ── (cấu hình nhắc nay nằm trong thời khóa biểu, lưu qua saveSchedule)
export const getCurrentReminder = (child) => get(`/api/remind/current/${child}`);
export const postRemindAck = (child, session, caseName) =>
  post("/api/remind/ack", { child, session, case: caseName });

// ── Hồ sơ người học ──
export const getLearner = () => get("/api/learner");
export const saveLearner = ({ full_name, name, grade, avatar }) => {
  const fd = new FormData();
  fd.append("full_name", full_name);
  fd.append("name", name || "");
  fd.append("grade", String(grade ?? 1));
  if (avatar) fd.append("avatar", avatar);
  return sendForm("/api/learner", fd);
};

// ── Môn học / bài giảng / bài tập (admin tự tạo) ──
export const getSubjects = () => get("/api/subjects");
export const createSubject = (name, icon) => post("/api/subjects", { name, icon });
export const updateSubject = (id, name, icon) => put(`/api/subjects/${id}`, { name, icon });
export const deleteSubject = (id) => del(`/api/subjects/${id}`);
export const addLesson = (subjectId, url, goal = "") =>
  post(`/api/subjects/${subjectId}/lessons`, { url, goal });
export const deleteLesson = (subjectId, lessonId) =>
  del(`/api/subjects/${subjectId}/lessons/${lessonId}`);
export const addExercise = (subjectId, lessonId, { title, content, image }) => {
  const fd = new FormData();
  fd.append("title", title || "");
  fd.append("content", content || "");
  if (image) fd.append("image", image);
  return sendForm(`/api/subjects/${subjectId}/lessons/${lessonId}/exercises`, fd);
};
export const deleteExercise = (subjectId, lessonId, exerciseId) =>
  del(`/api/subjects/${subjectId}/lessons/${lessonId}/exercises/${exerciseId}`);

// ── Entertainment ──
export const getEntertainmentStatus = (child) => get(`/api/entertainment/status/${child}`);

// ── Entertainment topics (kho do bố/mẹ tạo) — một kho duy nhất ("all") ──
export const getEntTopics = (bucket = "all") => get(`/api/entertainment/topics/${bucket}`);
export const getEntBrowse = (child) => get(`/api/entertainment/browse/${child}`);
export const deleteEntTopic = (child, topicId) =>
  del(`/api/entertainment/topics/${child}/${topicId}`);
export const addEntVideo = (child, topicId, url) =>
  post(`/api/entertainment/topics/${child}/${topicId}/videos`, { url });
export const deleteEntVideo = (child, topicId, videoId) =>
  del(`/api/entertainment/topics/${child}/${topicId}/videos/${videoId}`);
export const recordEntView = (topicId, videoId) =>
  post(`/api/entertainment/topics/all/${topicId}/videos/${videoId}/view`, {});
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

// ── Nghe nhạc (kho nhạc riêng, cùng cấu trúc với giải trí) ──
export const getMusicTopics = (bucket = "all") => get(`/api/music/topics/${bucket}`);
export const getMusicBrowse = (child) => get(`/api/music/browse/${child}`);
export const deleteMusicTopic = (child, topicId) =>
  del(`/api/music/topics/${child}/${topicId}`);
export const addMusicVideo = (child, topicId, url) =>
  post(`/api/music/topics/${child}/${topicId}/videos`, { url });
export const deleteMusicVideo = (child, topicId, videoId) =>
  del(`/api/music/topics/${child}/${topicId}/videos/${videoId}`);
export const recordMusicView = (topicId, videoId) =>
  post(`/api/music/topics/all/${topicId}/videos/${videoId}/view`, {});
export const postMusicVoiceSelect = (child, payload) =>
  post("/api/music/voice-select", { child, ...payload });
export const createMusicTopic = (child, name, imageFile) => {
  const fd = new FormData();
  fd.append("name", name);
  if (imageFile) fd.append("image", imageFile);
  return fetch(`${BASE}/api/music/topics/${child}`, { method: "POST", body: fd })
    .then((res) => {
      if (!res.ok) throw new Error(`POST music topics → ${res.status}`);
      return res.json();
    });
};
