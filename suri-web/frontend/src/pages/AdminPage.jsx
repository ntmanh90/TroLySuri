import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  getLessons, postLessonPlan, getReminders, saveReminders, getSchedule, saveSchedule,
  getEntTopics, createEntTopic, deleteEntTopic, addEntVideo, deleteEntVideo,
} from "../api/learningApi";

const CHILDREN = [
  { key: "khoi", label: "Tuấn Khôi" },
  { key: "khoa", label: "Tuấn Khoa" },
];
const SUBJECTS = [
  { key: "toan", label: "Toán" },
  { key: "tieng_viet", label: "Tiếng Việt" },
  { key: "tieng_anh", label: "Tiếng Anh" },
  { key: "ky_nang", label: "Kỹ năng" },
];
const DAYS = [
  { key: "mon", label: "T2" },
  { key: "tue", label: "T3" },
  { key: "wed", label: "T4" },
  { key: "thu", label: "T5" },
  { key: "fri", label: "T6" },
  { key: "sat", label: "T7" },
  { key: "sun", label: "CN" },
];
const ALL_DAYS = DAYS.map((d) => d.key);

function LessonPlanTab() {
  const [child, setChild] = useState("khoi");
  const [subject, setSubject] = useState("toan");
  const [data, setData] = useState(null);

  const load = () => { getLessons(child, subject).then(setData).catch(() => setData(null)); };
  useEffect(load, [child, subject]);

  const setToday = async (number) => {
    const updated = await postLessonPlan(child, subject, number);
    setData(updated);
  };

  return (
    <div>
      <div className="admin-filters">
        <select value={child} onChange={(e) => setChild(e.target.value)}>
          {CHILDREN.map((c) => <option key={c.key} value={c.key}>{c.label}</option>)}
        </select>
        <select value={subject} onChange={(e) => setSubject(e.target.value)}>
          {SUBJECTS.map((s) => <option key={s.key} value={s.key}>{s.label}</option>)}
        </select>
      </div>

      {!data ? <p>Đang tải...</p> : (
        <>
          <p className="admin-hint">
            Bài hôm nay: <b>số {data.planned_number}</b> · Đã hoàn thành: {data.completed_number}/{data.total}
          </p>
          <div className="admin-lesson-list">
            {data.items.map((it) => (
              <div key={it.number} className={`admin-lesson ${it.is_today ? "today" : ""}`}>
                <span className="admin-lesson-num">{it.number}</span>
                <span className="admin-lesson-name">
                  {it.completed ? "✅ " : it.is_today ? "▶ " : ""}{it.topic_name}
                </span>
                {!it.is_today && (
                  <button className="btn-small" onClick={() => setToday(it.number)}>Đặt hôm nay</button>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

const SESSION_LABELS = [
  { key: "morning", label: "🌅 Buổi sáng" },
  { key: "afternoon", label: "☀️ Buổi chiều" },
  { key: "evening", label: "🌙 Buổi tối" },
];
const AUDIENCES = [
  { key: "both", label: "Cả hai bé" },
  { key: "khoi", label: "Chỉ Khôi" },
  { key: "khoa", label: "Chỉ Khoa" },
];
const CASE_FIELDS = [
  { key: "prepare", label: "Sắp đến giờ học" },
  { key: "not_started", label: "Đến giờ chưa học" },
  { key: "overtime", label: "Quá giờ chưa xong" },
];

function RemindersTab() {
  const [sessions, setSessions] = useState({});
  const [saved, setSaved] = useState(false);

  useEffect(() => { getReminders().then((d) => setSessions(d.sessions || {})); }, []);

  const cfg = (key) => sessions[key] || {};

  const update = (sk, field, value) => {
    setSessions((s) => ({ ...s, [sk]: { ...s[sk], [field]: value } }));
    setSaved(false);
  };

  const updateScript = (sk, caseKey, value) => {
    setSessions((s) => ({
      ...s,
      [sk]: { ...s[sk], scripts: { ...(s[sk]?.scripts || {}), [caseKey]: value } },
    }));
    setSaved(false);
  };

  // Thiếu trường days = mọi ngày; list = chỉ ngày được tích
  const isDayOn = (r, key) => (r.days == null ? true : r.days.includes(key));

  const toggleDay = (sk, key) => {
    setSessions((s) => {
      const r = s[sk] || {};
      const base = r.days == null ? [...ALL_DAYS] : r.days;
      const set = new Set(base);
      set.has(key) ? set.delete(key) : set.add(key);
      const days = ALL_DAYS.filter((d) => set.has(d));
      return { ...s, [sk]: { ...r, days } };
    });
    setSaved(false);
  };

  const save = async () => {
    await saveReminders(sessions);
    setSaved(true);
  };

  return (
    <div>
      <p className="admin-hint">Cấu hình lịch nhắc theo từng buổi. Mỗi loại nhắc tối đa 3 lần, hết lần mà bé chưa làm sẽ báo bố.</p>
      {SESSION_LABELS.map(({ key: sk, label }) => {
        const r = cfg(sk);
        return (
          <div key={sk} className="admin-rule">
            <div className="admin-rule-row">
              <b className="admin-session-name">{label}</b>
              <label><input type="checkbox" checked={r.enabled !== false} onChange={(e) => update(sk, "enabled", e.target.checked)} /> Bật</label>
              <label>Đối tượng
                <select value={r.audience || "both"} onChange={(e) => update(sk, "audience", e.target.value)}>
                  {AUDIENCES.map((a) => <option key={a.key} value={a.key}>{a.label}</option>)}
                </select>
              </label>
            </div>
            <div className="admin-rule-row">
              <label>Giờ học <input value={r.study_at || ""} onChange={(e) => update(sk, "study_at", e.target.value)} placeholder="08:30" /></label>
              <label>Thời lượng (phút) <input type="number" value={r.duration_minutes ?? 90} onChange={(e) => update(sk, "duration_minutes", Number(e.target.value))} /></label>
            </div>
            <div className="admin-rule-row">
              <label>Nhắc trước (phút) <input type="number" value={r.prepare_before_minutes ?? 15} onChange={(e) => update(sk, "prepare_before_minutes", Number(e.target.value))} /></label>
              <label>Lặp mỗi (phút) <input type="number" value={r.repeat_every_minutes ?? 5} onChange={(e) => update(sk, "repeat_every_minutes", Number(e.target.value))} /></label>
              <label>Hoãn khi xác nhận (phút) <input type="number" value={r.snooze_minutes ?? 10} onChange={(e) => update(sk, "snooze_minutes", Number(e.target.value))} /></label>
              <label>Tối đa số lần <input type="number" value={r.max_reminders ?? 3} onChange={(e) => update(sk, "max_reminders", Number(e.target.value))} /></label>
            </div>
            <div className="admin-rule-row admin-days">
              <span className="admin-days-label">Ngày nhắc:</span>
              {DAYS.map((d) => (
                <label key={d.key} className={`admin-day ${isDayOn(r, d.key) ? "on" : ""}`}>
                  <input type="checkbox" checked={isDayOn(r, d.key)} onChange={() => toggleDay(sk, d.key)} />
                  {d.label}
                </label>
              ))}
            </div>
            {CASE_FIELDS.map((c) => (
              <label key={c.key} className="admin-script">
                <span className="admin-script-label">{c.label}:</span>
                <textarea
                  value={(r.scripts || {})[c.key] || ""}
                  onChange={(e) => updateScript(sk, c.key, e.target.value)}
                  placeholder={`Lời nhắc "${c.label}"...`}
                />
              </label>
            ))}
          </div>
        );
      })}
      <button className="btn-primary" onClick={save}>💾 Lưu lịch nhắc</button>
      {saved && <span className="admin-saved"> ✅ Đã lưu</span>}
    </div>
  );
}

const SCHEDULE_SESSIONS = [
  { key: "morning", label: "🌅 Buổi sáng" },
  { key: "afternoon", label: "☀️ Buổi chiều" },
  { key: "evening", label: "🌙 Buổi tối" },
];
const STEP_TIME_LABEL = {
  break: "☕ Giờ nghỉ",
  homework: "✏️ Làm bài tập",
  entertainment: "🎉 Giải trí",
  reading: "📕 Đọc sách",
};

function ScheduleTab() {
  const [schedule, setSchedule] = useState(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => { getSchedule().then(setSchedule).catch(() => setSchedule(null)); }, []);

  // Cập nhật 1 field số phút của bước thứ idx trong buổi sk (bất biến)
  const updateStep = (sk, idx, field, value) => {
    setSchedule((sc) => {
      const steps = sc[sk].steps.map((s, i) =>
        i === idx ? { ...s, [field]: value === "" ? "" : Number(value) } : s
      );
      return { ...sc, [sk]: { ...sc[sk], steps } };
    });
    setSaved(false);
  };

  const save = async () => {
    await saveSchedule(schedule);
    setSaved(true);
  };

  if (!schedule) return <p>Đang tải...</p>;

  return (
    <div>
      <p className="admin-hint">
        Chỉnh số phút từng bước có hẹn giờ trong mỗi buổi. Lưu xong, bé tải lại trang là có hiệu lực.
      </p>
      {SCHEDULE_SESSIONS.map(({ key: sk, label }) => {
        const sess = schedule[sk];
        if (!sess) return null;
        const timed = sess.steps
          .map((s, i) => ({ s, i }))
          .filter(({ s }) => STEP_TIME_LABEL[s.type]);
        return (
          <div key={sk} className="admin-rule">
            <div className="admin-rule-row">
              <b className="admin-session-name">{label}</b>
            </div>
            {timed.length === 0 ? (
              <p className="admin-hint">Buổi này không có bước hẹn giờ.</p>
            ) : timed.map(({ s, i }) => (
              <div key={i} className="admin-rule-row">
                <span className="admin-session-name">{STEP_TIME_LABEL[s.type]}</span>
                <label>Số phút
                  <input type="number" min="0" value={s.minutes ?? 0}
                    onChange={(e) => updateStep(sk, i, "minutes", e.target.value)} />
                </label>
                {s.type === "homework" && (
                  <label>Mở nút sau (phút)
                    <input type="number" min="0" value={s.min_minutes ?? 0}
                      onChange={(e) => updateStep(sk, i, "min_minutes", e.target.value)} />
                  </label>
                )}
              </div>
            ))}
          </div>
        );
      })}
      <button className="btn-primary" onClick={save}>💾 Lưu lịch học</button>
      {saved && <span className="admin-saved"> ✅ Đã lưu</span>}
    </div>
  );
}

const ENT_BUCKETS = [...CHILDREN, { key: "all", label: "🌟 Tất cả (dùng chung)" }];

function EntertainmentTab() {
  const [child, setChild] = useState("khoi");
  const [topics, setTopics] = useState([]);
  const [newName, setNewName] = useState("");
  const [newImage, setNewImage] = useState(null);
  const [videoUrls, setVideoUrls] = useState({});   // topicId -> ô nhập link
  const [busy, setBusy] = useState(false);

  const load = () => { getEntTopics(child).then((d) => setTopics(d.topics || [])).catch(() => setTopics([])); };
  useEffect(load, [child]);

  const addTopic = async () => {
    if (!newName.trim()) return;
    setBusy(true);
    try {
      await createEntTopic(child, newName.trim(), newImage);
      setNewName(""); setNewImage(null);
      document.getElementById("ent-img-input").value = "";
      load();
    } finally { setBusy(false); }
  };

  const removeTopic = async (id) => {
    if (!window.confirm("Xoá chủ đề này?")) return;
    await deleteEntTopic(child, id); load();
  };

  const addVideo = async (topicId) => {
    const url = (videoUrls[topicId] || "").trim();
    if (!url) return;
    setBusy(true);
    try {
      await addEntVideo(child, topicId, url);
      setVideoUrls((s) => ({ ...s, [topicId]: "" }));
      load();
    } catch {
      alert("Link YouTube không hợp lệ hoặc không thêm được.");
    } finally { setBusy(false); }
  };

  const removeVideo = async (topicId, videoId) => {
    await deleteEntVideo(child, topicId, videoId); load();
  };

  return (
    <div>
      <div className="admin-filters">
        <select value={child} onChange={(e) => setChild(e.target.value)}>
          {ENT_BUCKETS.map((c) => <option key={c.key} value={c.key}>{c.label}</option>)}
        </select>
      </div>
      <p className="admin-hint">
        Tạo chủ đề (tên + ảnh) rồi dán link YouTube — hệ thống tự lấy tiêu đề & ảnh thu nhỏ.
        {child === "all" && " Chủ đề trong “Tất cả” sẽ hiện cho cả hai bé."}
      </p>

      <div className="admin-ent-add">
        <input placeholder="Tên chủ đề mới..." value={newName} onChange={(e) => setNewName(e.target.value)} />
        <input id="ent-img-input" type="file" accept="image/*" onChange={(e) => setNewImage(e.target.files?.[0] || null)} />
        <button className="btn-primary" disabled={busy || !newName.trim()} onClick={addTopic}>➕ Thêm chủ đề</button>
      </div>

      {topics.length === 0 ? <p>Chưa có chủ đề nào.</p> : topics.map((t) => (
        <div key={t.id} className="admin-ent-topic">
          <div className="admin-ent-topic-head">
            <span className="admin-lesson-num">{t.number}</span>
            {t.image ? <img className="admin-ent-thumb" src={t.image} alt={t.name} /> : <span className="admin-ent-thumb placeholder">🎬</span>}
            <b className="admin-ent-name">{t.name}</b>
            <span className="admin-ent-count">{t.video_count} video</span>
            <button className="btn-small danger" onClick={() => removeTopic(t.id)}>🗑 Xoá</button>
          </div>

          <div className="admin-ent-videos">
            {t.videos.map((v) => (
              <div key={v.id} className="admin-ent-video">
                <span className="admin-ent-vnum">{v.number}</span>
                <img className="admin-ent-vthumb" src={v.thumbnail} alt="" />
                <span className="admin-ent-vtitle">{v.title || v.url}</span>
                <button className="btn-small danger" onClick={() => removeVideo(t.id, v.id)}>✕</button>
              </div>
            ))}
          </div>

          <div className="admin-ent-addvideo">
            <input
              placeholder="Dán link YouTube..."
              value={videoUrls[t.id] || ""}
              onChange={(e) => setVideoUrls((s) => ({ ...s, [t.id]: e.target.value }))}
              onKeyDown={(e) => { if (e.key === "Enter") addVideo(t.id); }}
            />
            <button className="btn-small" disabled={busy} onClick={() => addVideo(t.id)}>➕ Thêm video</button>
          </div>
        </div>
      ))}
    </div>
  );
}

export default function AdminPage() {
  const [tab, setTab] = useState("lessons");
  return (
    <div className="admin">
      <header className="admin-header">
        <Link to="/" className="btn-home-small">🏠</Link>
        <h1>⚙️ Quản lý</h1>
      </header>
      <div className="admin-tabs">
        <button className={tab === "lessons" ? "active" : ""} onClick={() => setTab("lessons")}>Đặt bài hôm nay</button>
        <button className={tab === "schedule" ? "active" : ""} onClick={() => setTab("schedule")}>🕐 Lịch học</button>
        <button className={tab === "reminders" ? "active" : ""} onClick={() => setTab("reminders")}>Lịch nhắc</button>
        <button className={tab === "entertainment" ? "active" : ""} onClick={() => setTab("entertainment")}>🎬 Giải trí</button>
      </div>
      <div className="admin-body">
        {tab === "lessons" && <LessonPlanTab />}
        {tab === "schedule" && <ScheduleTab />}
        {tab === "reminders" && <RemindersTab />}
        {tab === "entertainment" && <EntertainmentTab />}
      </div>
    </div>
  );
}
