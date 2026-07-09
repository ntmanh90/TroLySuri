import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  LEARNER,
  getLearner, saveLearner,
  getSubjects, createSubject, deleteSubject, addLesson, deleteLesson, addExercise, deleteExercise,
  getLessons, postLessonPlan,
  getSchedule, saveSchedule,
  getEntTopics, createEntTopic, deleteEntTopic, addEntVideo, deleteEntVideo,
  getMusicTopics, createMusicTopic, deleteMusicTopic, addMusicVideo, deleteMusicVideo,
  getSystemLog,
} from "../api/learningApi";

const DAYS = [
  { key: "mon", label: "T2" }, { key: "tue", label: "T3" }, { key: "wed", label: "T4" },
  { key: "thu", label: "T5" }, { key: "fri", label: "T6" }, { key: "sat", label: "T7" },
  { key: "sun", label: "CN" },
];
const ALL_DAYS = DAYS.map((d) => d.key);

const STEP_TYPES = [
  { key: "lesson", label: "📚 Bài giảng" },
  { key: "exercise", label: "📝 Bài tập" },
  { key: "break", label: "☕ Giờ nghỉ" },
  { key: "homework", label: "✏️ Làm bài (vở)" },
  { key: "entertainment", label: "🎉 Giải trí" },
  { key: "music", label: "🎵 Nghe nhạc" },
  { key: "reading", label: "📕 Đọc sách" },
];
const STEP_LABEL = Object.fromEntries(STEP_TYPES.map((s) => [s.key, s.label]));

const genId = (p) => `${p}_${Math.random().toString(36).slice(2, 8)}`;

// ── Tab Hồ sơ người học ───────────────────────────────────────────────────────
function ProfileTab() {
  const [p, setP] = useState(null);
  const [avatar, setAvatar] = useState(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => { getLearner().then(setP).catch(() => setP({ full_name: "", name: "", grade: 1, avatar: "" })); }, []);
  if (!p) return <p>Đang tải...</p>;

  const set = (k, v) => { setP((s) => ({ ...s, [k]: v })); setSaved(false); };
  const save = async () => {
    const updated = await saveLearner({ full_name: p.full_name, name: p.name, grade: p.grade, avatar });
    setP(updated); setAvatar(null);
    const el = document.getElementById("avatar-input"); if (el) el.value = "";
    setSaved(true);
  };

  const avatarPreview = avatar ? URL.createObjectURL(avatar) : p.avatar;

  return (
    <div className="profile-tab">
      <p className="admin-hint">Thông tin người học: họ tên, tên gọi (Suri xưng hô), lớp, ảnh đại diện.</p>
      <div className="profile-card">
        <div className="profile-avatar-col">
          <div className="profile-avatar">
            {avatarPreview ? <img src={avatarPreview} alt="avatar" /> : <span className="profile-avatar-ph">🧒</span>}
          </div>
          <label className="profile-avatar-btn">
            📷 Đổi ảnh
            <input id="avatar-input" type="file" accept="image/*" hidden
              onChange={(e) => { setAvatar(e.target.files?.[0] || null); setSaved(false); }} />
          </label>
          {avatar && <span className="profile-avatar-name">{avatar.name}</span>}
        </div>

        <div className="profile-fields">
          <label className="profile-field">
            <span className="profile-field-label">Họ tên đầy đủ</span>
            <input value={p.full_name || ""} onChange={(e) => set("full_name", e.target.value)} placeholder="Nguyễn Văn A" />
          </label>
          <label className="profile-field">
            <span className="profile-field-label">Tên gọi <em>(Suri xưng hô)</em></span>
            <input value={p.name || ""} onChange={(e) => set("name", e.target.value)} placeholder="vd: Bi" />
          </label>
          <label className="profile-field profile-field-grade">
            <span className="profile-field-label">Lớp</span>
            <input type="number" min="1" value={p.grade ?? 1} onChange={(e) => set("grade", Number(e.target.value))} />
          </label>
        </div>
      </div>

      <div className="profile-actions">
        <button className="btn-primary" onClick={save}>💾 Lưu hồ sơ</button>
        {saved && <span className="admin-saved">✅ Đã lưu</span>}
      </div>
    </div>
  );
}

// ── Tab Môn học (+ bài giảng + bài tập) ───────────────────────────────────────
function SubjectsTab() {
  const [subjects, setSubjects] = useState([]);
  const [active, setActive] = useState("");   // môn (tab) đang chọn
  const [openEx, setOpenEx] = useState(null); // lessonId đang mở form thêm bài tập
  const [newName, setNewName] = useState("");
  const [newIcon, setNewIcon] = useState("📚");
  const [urls, setUrls] = useState({});       // subjectId -> link bài
  const [goals, setGoals] = useState({});     // subjectId -> mục tiêu bài
  const [exForms, setExForms] = useState({}); // lessonId -> {title, content, image}
  const [busy, setBusy] = useState(false);

  const load = () => getSubjects().then((d) => setSubjects(d.subjects || [])).catch(() => setSubjects([]));
  useEffect(() => { load(); }, []);
  // Giữ tab hợp lệ: mặc định môn đầu nếu môn đang chọn không còn
  useEffect(() => {
    if (subjects.length && !subjects.find((s) => s.id === active)) setActive(subjects[0].id);
  }, [subjects, active]);

  const addSub = async () => {
    if (!newName.trim()) return;
    setBusy(true);
    try { await createSubject(newName.trim(), newIcon || "📚"); setNewName(""); setNewIcon("📚"); await load(); }
    finally { setBusy(false); }
  };
  const removeSub = async (id) => { if (window.confirm("Xoá môn này (cả bài & bài tập)?")) { await deleteSubject(id); load(); } };

  const addLes = async (sid) => {
    const url = (urls[sid] || "").trim(); if (!url) return;
    setBusy(true);
    try {
      const r = await addLesson(sid, url, goals[sid] || "");
      setUrls((s) => ({ ...s, [sid]: "" })); setGoals((s) => ({ ...s, [sid]: "" }));
      await load();
      if (r?.added > 1) alert(`Đã thêm ${r.added} bài từ playlist.`);
    }
    catch { alert("Link YouTube/playlist không hợp lệ hoặc không lấy được video."); }
    finally { setBusy(false); }
  };
  const removeLes = async (sid, lid) => { if (window.confirm("Xoá bài này?")) { await deleteLesson(sid, lid); load(); } };

  const exForm = (lid) => exForms[lid] || { title: "", content: "", image: null };
  const setExForm = (lid, patch) => setExForms((s) => ({ ...s, [lid]: { ...exForm(lid), ...patch } }));
  const addEx = async (sid, lid) => {
    const f = exForm(lid);
    if (!f.title.trim() && !f.content.trim() && !f.image) return;
    setBusy(true);
    try {
      await addExercise(sid, lid, f);
      setExForms((s) => ({ ...s, [lid]: { title: "", content: "", image: null } }));
      const el = document.getElementById(`eximg-${lid}`); if (el) el.value = "";
      await load();
    } finally { setBusy(false); }
  };
  const removeEx = async (sid, lid, eid) => { await deleteExercise(sid, lid, eid); load(); };

  return (
    <div>
      <p className="admin-hint">Tạo môn học, thêm bài giảng bằng link YouTube — dán <b>1 video</b>, hoặc link <b>có tham số <code>list=</code></b> (kể cả link xem video kèm playlist) để tự thêm <b>cả playlist</b>. Mỗi bài có thể thêm bài tập (tiêu đề + nội dung để Suri đọc, ảnh để bé xem).</p>

      <div className="admin-ent-add">
        <input className="admin-icon-input" value={newIcon} onChange={(e) => setNewIcon(e.target.value)} placeholder="📚" />
        <input placeholder="Tên môn mới (vd: Toán)..." value={newName} onChange={(e) => setNewName(e.target.value)} />
        <button className="btn-primary" disabled={busy || !newName.trim()} onClick={addSub}>➕ Thêm môn</button>
      </div>

      {subjects.length === 0 ? <p>Chưa có môn nào.</p> : (
        <>
          <div className="admin-subtabs">
            {subjects.map((s) => (
              <button key={s.id} className={`admin-subtab ${s.id === active ? "active" : ""}`} onClick={() => setActive(s.id)}>
                <span className="admin-subtab-icon">{s.icon}</span>
                <span>{s.name}</span>
                <span className="admin-subtab-count">{s.lesson_count}</span>
              </button>
            ))}
          </div>

          {(() => {
            const s = subjects.find((x) => x.id === active);
            if (!s) return null;
            return (
              <div className="admin-ent-topic">
                <div className="admin-ent-topic-head">
                  <span className="admin-lesson-num">{s.icon}</span>
                  <b className="admin-ent-name">{s.name}</b>
                  <span className="admin-ent-count">{s.lesson_count} bài</span>
                  <button className="btn-small danger" onClick={() => removeSub(s.id)}>🗑 Xoá môn</button>
                </div>

                <div className="admin-ent-addvideo">
                  <input placeholder="Dán link 1 video hoặc cả playlist YouTube..." value={urls[s.id] || ""} onChange={(e) => setUrls((u) => ({ ...u, [s.id]: e.target.value }))} />
                  <input placeholder="Mục tiêu (tuỳ chọn)" value={goals[s.id] || ""} onChange={(e) => setGoals((g) => ({ ...g, [s.id]: e.target.value }))} />
                  <button className="btn-small" disabled={busy} onClick={() => addLes(s.id)}>➕ Thêm bài</button>
                </div>

                {s.lessons.length === 0 ? <p className="admin-hint">Môn này chưa có bài. Dán link video/playlist ở trên để thêm.</p> : s.lessons.map((le) => (
                  <div key={le.id} className="admin-lesson-block">
                    <div className="admin-ent-video">
                      <span className="admin-ent-vnum">{le.number}</span>
                      {le.thumbnail ? <img className="admin-ent-vthumb" src={le.thumbnail} alt="" /> : null}
                      <span className="admin-ent-vtitle">{le.title || le.url}</span>
                      <button className="btn-small" onClick={() => setOpenEx(openEx === le.id ? null : le.id)}>
                        📝 Bài tập{le.exercise_count ? ` (${le.exercise_count})` : ""}
                      </button>
                      <button className="btn-small danger" onClick={() => removeLes(s.id, le.id)}>✕</button>
                    </div>

                    {openEx === le.id && (
                      <div className="admin-ex-list">
                        {le.exercises.map((ex) => (
                          <div key={ex.id} className="admin-ex-row">
                            <span className="admin-ent-vnum">{ex.number}</span>
                            {ex.image ? <img className="admin-ent-vthumb" src={ex.image} alt="" /> : <span className="admin-ent-vthumb placeholder">📝</span>}
                            <span className="admin-ent-vtitle">{ex.title || ex.content}</span>
                            <button className="btn-small danger" onClick={() => removeEx(s.id, le.id, ex.id)}>✕</button>
                          </div>
                        ))}
                        <div className="admin-ex-add">
                          <input placeholder="Tiêu đề bài tập" value={exForm(le.id).title} onChange={(e) => setExForm(le.id, { title: e.target.value })} />
                          <textarea placeholder="Nội dung (Suri sẽ đọc)" value={exForm(le.id).content} onChange={(e) => setExForm(le.id, { content: e.target.value })} />
                          <input id={`eximg-${le.id}`} type="file" accept="image/*" onChange={(e) => setExForm(le.id, { image: e.target.files?.[0] || null })} />
                          <button className="btn-small" disabled={busy} onClick={() => addEx(s.id, le.id)}>➕ Thêm bài tập</button>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            );
          })()}
        </>
      )}
    </div>
  );
}

// ── Tab Kế hoạch bài (đặt bài hôm nay) ────────────────────────────────────────
function LessonPlanTab() {
  const [subjects, setSubjects] = useState([]);
  const [subject, setSubject] = useState("");
  const [data, setData] = useState(null);

  useEffect(() => {
    getSubjects().then((d) => {
      setSubjects(d.subjects || []);
      if (d.subjects?.[0]) setSubject(d.subjects[0].id);
    });
  }, []);
  useEffect(() => { if (subject) getLessons(LEARNER, subject).then(setData).catch(() => setData(null)); }, [subject]);

  const setToday = async (number) => setData(await postLessonPlan(LEARNER, subject, number));

  if (subjects.length === 0) return <p className="admin-hint">Chưa có môn nào — tạo ở tab “Môn học” trước nhé.</p>;

  return (
    <div>
      <div className="admin-filters">
        <select value={subject} onChange={(e) => setSubject(e.target.value)}>
          {subjects.map((s) => <option key={s.id} value={s.id}>{s.icon} {s.name}</option>)}
        </select>
      </div>
      {!data ? <p>Đang tải...</p> : (
        <>
          <p className="admin-hint">Bài hôm nay: <b>số {data.planned_number}</b> · Đã hoàn thành: {data.completed_number}/{data.total}</p>
          <div className="admin-lesson-list">
            {data.items.map((it) => (
              <div key={it.number} className={`admin-lesson ${it.is_today ? "today" : ""}`}>
                <span className="admin-lesson-num">{it.number}</span>
                <span className="admin-lesson-name">{it.completed ? "✅ " : it.is_today ? "▶ " : ""}{it.topic_name}</span>
                {!it.is_today && <button className="btn-small" onClick={() => setToday(it.number)}>Đặt hôm nay</button>}
              </div>
            ))}
            {data.items.length === 0 && <p>Môn này chưa có bài.</p>}
          </div>
        </>
      )}
    </div>
  );
}

// ── Tab Thời khóa biểu (buổi động + giờ bắt đầu + ngày + chuỗi bước + lời nhắc) ─
// Mặc định bật "nhắc quá giờ bước" cho việc học, tắt cho giải trí/nghỉ (khớp backend).
const STEP_REMIND_DEFAULT = {
  lesson: true, exercise: true, homework: true,
  break: false, entertainment: false, music: false, reading: false,
};
const DEF_REMIND = {
  enabled: true, ai_dynamic: true, prepare_before_minutes: 15, repeat_every_minutes: 5,
  snooze_minutes: 10, max_reminders: 3, scripts: { prepare: "", not_started: "" },
};

function ScheduleTab() {
  const [sessions, setSessions] = useState(null);
  const [subjects, setSubjects] = useState([]);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getSchedule().then((d) => setSessions(d.sessions || [])).catch(() => setSessions([]));
    getSubjects().then((d) => setSubjects(d.subjects || [])).catch(() => setSubjects([]));
  }, []);

  const dirty = () => setSaved(false);
  const updSession = (i, patch) => { setSessions((ss) => ss.map((s, k) => k === i ? { ...s, ...patch } : s)); dirty(); };
  const addSession = () => { setSessions((ss) => [...ss, { id: genId("s"), label: "Buổi mới", start_time: "08:00", end_time: "09:00", days: null, steps: [] }]); dirty(); };
  const removeSession = (i) => { setSessions((ss) => ss.filter((_, k) => k !== i)); dirty(); };

  const isDayOn = (s, key) => (s.days == null ? true : s.days.includes(key));
  const toggleDay = (i, key) => {
    setSessions((ss) => ss.map((s, k) => {
      if (k !== i) return s;
      const base = s.days == null ? [...ALL_DAYS] : s.days;
      const set = new Set(base);
      set.has(key) ? set.delete(key) : set.add(key);
      return { ...s, days: ALL_DAYS.filter((d) => set.has(d)) };
    }));
    dirty();
  };

  const remindOf = (s) => s.remind || DEF_REMIND;
  const updRemind = (i, field, value) => updSession(i, { remind: { ...remindOf(sessions[i]), [field]: value } });
  const updRemindScript = (i, key, value) => {
    const r = remindOf(sessions[i]);
    updSession(i, { remind: { ...r, scripts: { ...(r.scripts || {}), [key]: value } } });
  };

  const defStep = (type) => {
    const base = (() => {
      switch (type) {
        case "lesson":
        case "exercise": return { type, subject: subjects[0]?.id || "" };
        case "break": return { type, minutes: 15, label: "Giờ nghỉ" };
        case "homework": return { type, minutes: 45, min_minutes: 15, label: "Làm bài tập", prompt: "Con đã làm xong chưa?" };
        case "entertainment": return { type, minutes: 30 };
        case "music": return { type, minutes: 15 };
        case "reading": return { type, minutes: 15, label: "Đọc sách" };
        default: return { type };
      }
    })();
    base.remind = STEP_REMIND_DEFAULT[type] ?? false;
    if (base.remind && base.minutes) base.remind_after_minutes = base.minutes;
    return base;
  };
  const addStep = (i, type) => { setSessions((ss) => ss.map((s, k) => k === i ? { ...s, steps: [...s.steps, defStep(type)] } : s)); dirty(); };
  const updStep = (i, j, patch) => {
    setSessions((ss) => ss.map((s, k) => k === i ? { ...s, steps: s.steps.map((st, m) => m === j ? { ...st, ...patch } : st) } : s));
    dirty();
  };
  const removeStep = (i, j) => { setSessions((ss) => ss.map((s, k) => k === i ? { ...s, steps: s.steps.filter((_, m) => m !== j) } : s)); dirty(); };
  const moveStep = (i, j, dir) => {
    setSessions((ss) => ss.map((s, k) => {
      if (k !== i) return s;
      const steps = [...s.steps]; const t = j + dir;
      if (t < 0 || t >= steps.length) return s;
      [steps[j], steps[t]] = [steps[t], steps[j]];
      return { ...s, steps };
    }));
    dirty();
  };

  const save = async () => { await saveSchedule({ sessions }); setSaved(true); };

  if (!sessions) return <p>Đang tải...</p>;

  return (
    <div>
      <p className="admin-hint">Mỗi buổi: đặt giờ bắt đầu + ngày trong tuần, rồi thêm các bước theo thứ tự (kéo bằng nút ▲▼). Bài giảng/bài tập chọn theo môn — hệ thống tự lấy “bài hôm nay”.</p>
      {sessions.map((s, i) => (
        <div key={s.id} className="admin-rule">
          <div className="admin-rule-row">
            <label>Tên buổi <input value={s.label || ""} onChange={(e) => updSession(i, { label: e.target.value })} /></label>
            <label>Giờ bắt đầu <input type="time" value={s.start_time || "08:00"} onChange={(e) => updSession(i, { start_time: e.target.value })} /></label>
            <label>Giờ kết thúc <input type="time" value={s.end_time || ""} onChange={(e) => updSession(i, { end_time: e.target.value })} /></label>
            <button className="btn-small danger" onClick={() => removeSession(i)}>🗑 Xoá buổi</button>
          </div>
          <div className="admin-rule-row admin-days">
            <span className="admin-days-label">Ngày:</span>
            {DAYS.map((d) => (
              <label key={d.key} className={`admin-day ${isDayOn(s, d.key) ? "on" : ""}`}>
                <input type="checkbox" checked={isDayOn(s, d.key)} onChange={() => toggleDay(i, d.key)} />{d.label}
              </label>
            ))}
          </div>

          {/* Lời nhắc "vào học đúng giờ" của cả buổi */}
          {(() => {
            const r = remindOf(s);
            return (
              <div className="admin-remind">
                <div className="admin-rule-row">
                  <label><input type="checkbox" checked={r.enabled !== false} onChange={(e) => updRemind(i, "enabled", e.target.checked)} /> 🔔 Nhắc vào học</label>
                  <label>Nhắc trước (phút) <input type="number" min="0" value={r.prepare_before_minutes ?? 15} onChange={(e) => updRemind(i, "prepare_before_minutes", Number(e.target.value))} /></label>
                  <label>Lặp (phút) <input type="number" min="0" value={r.repeat_every_minutes ?? 5} onChange={(e) => updRemind(i, "repeat_every_minutes", Number(e.target.value))} /></label>
                  <label>Hoãn (phút) <input type="number" min="0" value={r.snooze_minutes ?? 10} onChange={(e) => updRemind(i, "snooze_minutes", Number(e.target.value))} /></label>
                  <label>Tối đa lần <input type="number" min="0" value={r.max_reminders ?? 3} onChange={(e) => updRemind(i, "max_reminders", Number(e.target.value))} /></label>
                </div>
                <div className="admin-rule-row">
                  <label title="Suri tự diễn đạt câu nhắc, đa dạng và đổi giọng theo số lần nhắc; lỗi/tắt thì dùng câu dự phòng bên dưới">
                    <input type="checkbox" checked={r.ai_dynamic !== false} onChange={(e) => updRemind(i, "ai_dynamic", e.target.checked)} /> ✨ Cho Suri tự diễn đạt lời nhắc (đa dạng, đổi giọng theo số lần)
                  </label>
                </div>
                <label className="admin-script">
                  <span className="admin-script-label">Câu dự phòng “sắp đến giờ học”:</span>
                  <textarea value={(r.scripts || {}).prepare || ""} onChange={(e) => updRemindScript(i, "prepare", e.target.value)} placeholder="vd: sắp tới giờ học {mon} rồi, chuẩn bị nhé!" />
                </label>
                <label className="admin-script">
                  <span className="admin-script-label">Câu dự phòng “đến giờ chưa học”:</span>
                  <textarea value={(r.scripts || {}).not_started || ""} onChange={(e) => updRemindScript(i, "not_started", e.target.value)} placeholder="vd: tới giờ học {mon} rồi, mình bắt đầu nào!" />
                </label>
              </div>
            );
          })()}

          {s.steps.map((st, j) => (
            <div key={j} className="admin-step-row">
              <span className="admin-step-type">{STEP_LABEL[st.type] || st.type}</span>
              {(st.type === "lesson" || st.type === "exercise") && (
                <select value={st.subject || ""} onChange={(e) => updStep(i, j, { subject: e.target.value })}>
                  <option value="">— chọn môn —</option>
                  {subjects.map((su) => <option key={su.id} value={su.id}>{su.icon} {su.name}</option>)}
                </select>
              )}
              {["break", "homework", "entertainment", "music", "reading"].includes(st.type) && (
                <label>Phút <input type="number" min="0" value={st.minutes ?? 0} onChange={(e) => updStep(i, j, { minutes: Number(e.target.value) })} /></label>
              )}
              {st.type === "homework" && (
                <label>Mở nút sau <input type="number" min="0" value={st.min_minutes ?? 0} onChange={(e) => updStep(i, j, { min_minutes: Number(e.target.value) })} /></label>
              )}
              <label className="admin-step-remind" title="Nhắc nếu ở bước này quá lâu">
                <input type="checkbox" checked={st.remind === true} onChange={(e) => updStep(i, j, { remind: e.target.checked })} /> 🔔
              </label>
              {st.remind && (
                <>
                  <label>quá <input type="number" min="0" value={st.remind_after_minutes ?? st.minutes ?? 0} onChange={(e) => updStep(i, j, { remind_after_minutes: Number(e.target.value) })} />′</label>
                  <input className="admin-step-remind-script" placeholder="câu nhắc (trống = mặc định)" value={st.remind_script || ""} onChange={(e) => updStep(i, j, { remind_script: e.target.value })} />
                </>
              )}
              <button className="btn-small" onClick={() => moveStep(i, j, -1)}>▲</button>
              <button className="btn-small" onClick={() => moveStep(i, j, 1)}>▼</button>
              <button className="btn-small danger" onClick={() => removeStep(i, j)}>✕</button>
            </div>
          ))}

          <div className="admin-step-add">
            <span>Thêm bước:</span>
            {STEP_TYPES.map((t) => <button key={t.key} className="btn-small" onClick={() => addStep(i, t.key)}>{t.label}</button>)}
          </div>
        </div>
      ))}
      <button className="btn-small" onClick={addSession}>➕ Thêm buổi</button>
      <div style={{ marginTop: 12 }}>
        <button className="btn-primary" onClick={save}>💾 Lưu thời khóa biểu</button>
        {saved && <span className="admin-saved"> ✅ Đã lưu</span>}
      </div>
    </div>
  );
}

// ── Quản lý kho "chủ đề → video" (dùng chung cho Giải trí & Nghe nhạc) ─────────
const TOPIC_BUCKET = "all";

function TopicManagerTab({ api, icon, hint, inputId, unit, emptyText }) {
  const [topics, setTopics] = useState([]);
  const [active, setActive] = useState("");   // chủ đề (tab) đang chọn
  const [newName, setNewName] = useState("");
  const [newImage, setNewImage] = useState(null);
  const [videoUrls, setVideoUrls] = useState({});
  const [busy, setBusy] = useState(false);

  const load = () => api.getTopics(TOPIC_BUCKET).then((d) => setTopics(d.topics || [])).catch(() => setTopics([]));
  useEffect(() => { load(); }, []);
  useEffect(() => {
    if (topics.length && !topics.find((t) => t.id === active)) setActive(topics[0].id);
  }, [topics, active]);

  const addTopic = async () => {
    if (!newName.trim()) return;
    setBusy(true);
    try {
      const t = await api.createTopic(TOPIC_BUCKET, newName.trim(), newImage);
      setNewName(""); setNewImage(null);
      const el = document.getElementById(inputId); if (el) el.value = "";
      await load();
      if (t?.id) setActive(t.id);
    } finally { setBusy(false); }
  };
  const removeTopic = async (id) => { if (window.confirm("Xoá chủ đề này?")) { await api.deleteTopic(TOPIC_BUCKET, id); load(); } };
  const addVideo = async (topicId) => {
    const urls = (videoUrls[topicId] || "")
      .split("\n").map((u) => u.trim()).filter(Boolean);
    if (!urls.length) return;
    setBusy(true);
    const failed = [];
    try {
      for (const url of urls) {
        try { await api.addVideo(TOPIC_BUCKET, topicId, url); }
        catch { failed.push(url); }
      }
      setVideoUrls((s) => ({ ...s, [topicId]: failed.join("\n") }));
      await load();
      if (failed.length) alert(`Có ${failed.length} link không hợp lệ (đã giữ lại trong ô để bạn sửa).`);
    } finally { setBusy(false); }
  };
  const removeVideo = async (topicId, videoId) => { await api.deleteVideo(TOPIC_BUCKET, topicId, videoId); load(); };

  return (
    <div>
      <p className="admin-hint">{hint}</p>
      <div className="admin-ent-add">
        <input placeholder="Tên chủ đề mới..." value={newName} onChange={(e) => setNewName(e.target.value)} />
        <input id={inputId} type="file" accept="image/*" onChange={(e) => setNewImage(e.target.files?.[0] || null)} />
        <button className="btn-primary" disabled={busy || !newName.trim()} onClick={addTopic}>➕ Thêm chủ đề</button>
      </div>

      {topics.length === 0 ? <p>Chưa có chủ đề nào.</p> : (
        <>
          <div className="admin-subtabs">
            {topics.map((t) => (
              <button key={t.id} className={`admin-subtab ${t.id === active ? "active" : ""}`} onClick={() => setActive(t.id)}>
                {t.image ? <img className="admin-subtab-img" src={t.image} alt="" /> : <span className="admin-subtab-icon">{icon}</span>}
                <span>{t.name}</span>
                <span className="admin-subtab-count">{t.video_count}</span>
              </button>
            ))}
          </div>

          {(() => {
            const t = topics.find((x) => x.id === active);
            if (!t) return null;
            return (
              <div className="admin-ent-topic">
                <div className="admin-ent-topic-head">
                  {t.image ? <img className="admin-ent-thumb" src={t.image} alt={t.name} /> : <span className="admin-ent-thumb placeholder">{icon}</span>}
                  <b className="admin-ent-name">{t.name}</b>
                  <span className="admin-ent-count">{t.video_count} {unit}</span>
                  <span className="admin-ent-views" title="Tổng số lần xem của chủ đề">👁 {t.total_views || 0} lượt xem</span>
                  <button className="btn-small danger" onClick={() => removeTopic(t.id)}>🗑 Xoá</button>
                </div>
                <div className="admin-ent-addvideo">
                  <textarea className="admin-ent-urls" rows={3}
                    placeholder="Dán link YouTube — mỗi link một dòng để thêm nhiều cùng lúc..." value={videoUrls[t.id] || ""}
                    onChange={(e) => setVideoUrls((s) => ({ ...s, [t.id]: e.target.value }))}
                    onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); addVideo(t.id); } }} />
                  <button className="btn-small" disabled={busy} onClick={() => addVideo(t.id)}>➕ Thêm {unit}</button>
                </div>
                <div className="admin-ent-videos">
                  {t.videos.map((v) => (
                    <div key={v.id} className="admin-ent-video">
                      <span className="admin-ent-vnum">{v.number}</span>
                      <img className="admin-ent-vthumb" src={v.thumbnail} alt="" />
                      <span className="admin-ent-vtitle">{v.title || v.url}</span>
                      <span className="admin-ent-vviews" title="Số lần đã xem">👁 {v.views || 0}</span>
                      <button className="btn-small danger" onClick={() => removeVideo(t.id, v.id)}>✕</button>
                    </div>
                  ))}
                  {t.videos.length === 0 && <p className="admin-hint">{emptyText}</p>}
                </div>
              </div>
            );
          })()}
        </>
      )}
    </div>
  );
}

// ── Tab Giải trí (kho video) ──────────────────────────────────────────────────
function EntertainmentTab() {
  return (
    <TopicManagerTab
      api={{ getTopics: getEntTopics, createTopic: createEntTopic, deleteTopic: deleteEntTopic, addVideo: addEntVideo, deleteVideo: deleteEntVideo }}
      icon="🎬" inputId="ent-img-input" unit="video"
      hint="Tạo chủ đề (tên + ảnh) rồi dán link YouTube (mỗi link một dòng để thêm nhiều cùng lúc) — hệ thống tự lấy tiêu đề & ảnh thu nhỏ."
      emptyText="Chủ đề này chưa có video."
    />
  );
}

// ── Tab Nghe nhạc (kho nhạc riêng) ────────────────────────────────────────────
function MusicTab() {
  return (
    <TopicManagerTab
      api={{ getTopics: getMusicTopics, createTopic: createMusicTopic, deleteTopic: deleteMusicTopic, addVideo: addMusicVideo, deleteVideo: deleteMusicVideo }}
      icon="🎵" inputId="music-img-input" unit="bài hát"
      hint="Tạo chủ đề nhạc (tên + ảnh) rồi dán link nhạc YouTube (mỗi link một dòng để thêm nhiều cùng lúc) — hệ thống tự lấy tiêu đề & ảnh thu nhỏ."
      emptyText="Chủ đề này chưa có bài hát."
    />
  );
}

// ── Tab Hệ thống (nhật ký theo dõi độ ổn định) ────────────────────────────────
const STATUS_INFO = {
  ok: { dot: "🟢", text: "Đang chạy bình thường", cls: "sys-status-ok" },
  warning: { dot: "🟡", text: "Có cảnh báo", cls: "sys-status-warning" },
  error: { dot: "🔴", text: "Có lỗi", cls: "sys-status-error" },
};
const LEVEL_LABEL = { info: "Thông tin", warning: "Cảnh báo", error: "Lỗi" };

function SystemLogTab() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");

  const load = () => {
    getSystemLog().then((d) => { setData(d); setErr(""); }).catch((e) => setErr(String(e)));
  };
  useEffect(() => {
    load();
    const id = setInterval(load, 15000);  // tự làm mới mỗi 15s
    return () => clearInterval(id);
  }, []);

  if (err) return <p className="admin-hint">Không tải được nhật ký: {err}</p>;
  if (!data) return <p className="admin-hint">Đang tải…</p>;

  const st = STATUS_INFO[data.status] || STATUS_INFO.ok;
  const c = data.counts || {};
  const entries = [...(data.entries || [])].reverse();  // mới nhất trên cùng

  return (
    <div className="admin-section sys-log">
      <div className={`sys-status ${st.cls}`}>
        <span className="sys-status-dot">{st.dot}</span>
        <span className="sys-status-text">{st.text}</span>
      </div>
      <p className="admin-hint">
        Hôm nay: {c.info || 0} thông tin · {c.warning || 0} cảnh báo · {c.error || 0} lỗi
        {data.last_heartbeat ? ` · Nhịp tim gần nhất: ${data.last_heartbeat}` : ""}
        <button className="btn-small" style={{ marginLeft: 8 }} onClick={load}>↻ Làm mới</button>
      </p>
      {entries.length === 0 ? (
        <p className="admin-hint">Chưa có sự kiện nào hôm nay.</p>
      ) : (
        <table className="admin-table sys-table">
          <thead>
            <tr><th>Giờ</th><th>Mức</th><th>Nguồn</th><th>Nội dung</th></tr>
          </thead>
          <tbody>
            {entries.map((e, i) => (
              <tr key={i} className={`sys-row-${e.level}`}>
                <td>{e.time}</td>
                <td>{LEVEL_LABEL[e.level] || e.level}</td>
                <td>{e.source}</td>
                <td>{e.message}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

const TABS = [
  { key: "profile", label: "👤 Hồ sơ", el: ProfileTab },
  { key: "subjects", label: "📚 Môn học", el: SubjectsTab },
  { key: "lessons", label: "📌 Bài hôm nay", el: LessonPlanTab },
  { key: "schedule", label: "🕐 Thời khóa biểu", el: ScheduleTab },
  { key: "entertainment", label: "🎬 Giải trí", el: EntertainmentTab },
  { key: "music", label: "🎵 Nghe nhạc", el: MusicTab },
  { key: "system", label: "🩺 Hệ thống", el: SystemLogTab },
];

export default function AdminPage() {
  const [tab, setTab] = useState("profile");
  const Active = (TABS.find((t) => t.key === tab) || TABS[0]).el;
  return (
    <div className="admin">
      <header className="admin-header">
        <Link to="/" className="btn-home-small">🏠</Link>
        <h1>⚙️ Quản lý</h1>
      </header>
      <div className="admin-tabs">
        {TABS.map((t) => (
          <button key={t.key} className={tab === t.key ? "active" : ""} onClick={() => setTab(t.key)}>{t.label}</button>
        ))}
      </div>
      <div className="admin-body"><Active /></div>
    </div>
  );
}
