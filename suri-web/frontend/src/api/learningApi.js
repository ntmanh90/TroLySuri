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

export const getSessionCurrent = () => get("/api/session/current");
export const getCurrentTopic = (child, subject) => get(`/api/topic/current/${child}/${subject}`);
export const getVideo = (child, subject, topicId) => get(`/api/video/${child}/${subject}/${topicId}`);
export const postLessonWatched = (child, subject, topicId) =>
  post("/api/lesson/watched", { child, subject, topic_id: topicId });
export const generateQuiz = (child, subject, topicId) =>
  post("/api/quiz/generate", { child, subject, topic_id: topicId });
export const submitQuiz = (child, subject, topicId, firstAttemptAnswers) =>
  post("/api/quiz/submit", { child, subject, topic_id: topicId, first_attempt_answers: firstAttemptAnswers });
export const getProgress = (child) => get(`/api/progress/${child}`);
export const getEntertainmentStatus = () => get("/api/entertainment/status");
export const getEntertainmentVideos = (child) => get(`/api/entertainment/videos/${child}`);
export const getMusicVideos = () => get("/api/entertainment/music");
export const getRandomVideos = (child, count = 12) =>
  get(`/api/entertainment/random-videos/${child}?count=${count}`);
