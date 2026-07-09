import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { LEARNER, getLearner, getStepCurrent, postStepComplete, getSchedule, getCurrentReminder, postRemindAck } from "../api/learningApi";
import { useSuriVoice } from "../hooks/useSuriVoice";
import { playRing } from "../utils/sound";
import * as wp from "../utils/watchProgress";
import SuriMascot from "../components/SuriMascot";
import SessionProgress from "../components/SessionProgress";
import Celebration from "../components/Celebration";
import ChildPhoto from "../components/ChildPhoto";
import LessonStep from "../components/steps/LessonStep";
import ExerciseStep from "../components/steps/ExerciseStep";
import HomeworkStep from "../components/steps/HomeworkStep";
import BreakStep from "../components/steps/BreakStep";
import EntertainmentStep from "../components/steps/EntertainmentStep";
import MusicStep from "../components/steps/MusicStep";
import ReadingStep from "../components/steps/ReadingStep";

const SESSION_EMOJI = { morning: "🌅", afternoon: "☀️", evening: "🌙" };

export default function ChildFlowPage() {
  const child = LEARNER;
  const [profile, setProfile] = useState({ name: "bé", avatar: "" });
  const ten = profile.name || "bé";
  const voice = useSuriVoice();
  const [step, setStep] = useState(null);
  const [loading, setLoading] = useState(true);
  const [celebrate, setCelebrate] = useState(false);
  const [action, setAction] = useState(null);
  const scheduleRef = useRef(null);
  const announcedRef = useRef("");
  const [reminder, setReminder] = useState(null);   // {session, case, message} | null
  const reminderKeyRef = useRef("");
  const ringRef = useRef(null);
  const speakTimerRef = useRef(null);

  const stopRing = useCallback(() => {
    if (ringRef.current) { ringRef.current.stop(); ringRef.current = null; }
    if (speakTimerRef.current) { clearTimeout(speakTimerRef.current); speakTimerRef.current = null; }
  }, []);

  const stepsOf = useCallback((sid) =>
    (scheduleRef.current?.sessions || []).find((s) => s.id === sid)?.steps || [], []);

  const entMinutes = useCallback((session) => {
    const ent = stepsOf(session).find((s) => s.type === "entertainment");
    return ent?.minutes || 0;
  }, [stepsOf]);

  const loadStep = useCallback(async () => {
    const data = await getStepCurrent(child);
    setStep(data);
    setLoading(false);
  }, [child]);

  useEffect(() => {
    (async () => {
      try { setProfile(await getLearner()); } catch { /* noop */ }
      try { scheduleRef.current = await getSchedule(); } catch { /* noop */ }
      await loadStep();
    })();
  }, [loadStep]);

  // Giọng nói khi bước thay đổi
  useEffect(() => {
    if (!step) return;
    const key = `${step.session}:${step.step_index}:${step.type}`;
    if (announcedRef.current === key) return;
    announcedRef.current = key;

    const { type, session } = step;
    if (type === "lesson") {
      if (wp.read(child, session, step.video?.video_id)) {
        // Đang xem dở (reload) → tự tua tiếp, nói câu "xem tiếp" thay vì "bấm Bắt đầu"
        voice.say("lesson_resume", { ten, mon: step.subject_label });
      } else if (step.step_index === 0 && step.is_first_lesson) {
        const soBai = (step.video?.index ?? 0) + 1;
        voice.say("session_greeting",
          { ten, mon: step.subject_label, so_bai: soBai, phut: entMinutes(session) },
          session);
      } else {
        voice.say("lesson_intro", { ten, mon: step.subject_label });
      }
    } else if (type === "homework") {
      voice.say("homework_reminder", { ten });
    } else if (type === "break") {
      voice.say("break_intro", { ten });
    } else if (type === "entertainment") {
      // Phát theo số phút CÒN LẠI thật (tính từ started_at), không phải tổng cứng
      const startMs = step.started_at ? new Date(step.started_at).getTime() : Date.now();
      const remainSec = Math.max(0, (step.minutes || 0) * 60 - Math.floor((Date.now() - startMs) / 1000));
      const phut = Math.max(1, Math.round(remainSec / 60));
      voice.say("entertainment_unlock", { ten, phut });
      const today = new Date().toISOString().slice(0, 10);
      const ckey = `celebrated:${child}:${today}:${session}`;
      if (!sessionStorage.getItem(ckey)) {
        sessionStorage.setItem(ckey, "1");
        setCelebrate(true);
      }
    } else if (type === "reading") {
      voice.say("reading_intro", { ten });
    } else if (type === "done") {
      voice.say("session_end", { ten });
      setAction({ buttons: [{ label: "🏠 Trang chủ", to: "/", variant: "secondary" }] });
    }
  }, [step, voice, ten, entMinutes, child]);

  const handleComplete = useCallback(async () => {
    try { await postStepComplete(child); } catch { /* noop */ }
    await loadStep();
  }, [child, loadStep]);

  // Poll lời nhắc đang đến hạn cho bé (thay cho cửa sổ /remind cũ)
  useEffect(() => {
    let alive = true;
    const poll = async () => {
      try {
        const r = await getCurrentReminder(child);
        if (!alive) return;
        setReminder(r && r.message ? { session: r.session, case: r.case, message: r.message } : null);
      } catch { /* noop */ }
    };
    poll();
    const id = setInterval(poll, 20000);
    return () => { alive = false; clearInterval(id); };
  }, [child]);

  // Khi có lời nhắc MỚI: reng chuông 10s rồi Suri đọc lời nhắc
  useEffect(() => {
    if (!reminder) { reminderKeyRef.current = ""; return; }
    // Khoá theo MỨC giọng (level): câu đổi trong cùng mức (tĩnh→AI) không reng lại;
    // đổi mức (leo thang) thì reng lại. Không có level (AI tắt) → khoá theo nội dung.
    const key = `${reminder.session}:${reminder.case}:${reminder.level || reminder.message}`;
    if (reminderKeyRef.current === key) return;   // đã reng cho lời nhắc này rồi
    reminderKeyRef.current = key;
    stopRing();
    ringRef.current = playRing(10000);
    const msg = reminder.message;
    speakTimerRef.current = setTimeout(() => voice.sayText(msg), 10000);
  }, [reminder, voice, stopRing]);

  useEffect(() => stopRing, [stopRing]);

  const dismissReminder = useCallback(async () => {
    stopRing();
    const r = reminder;
    setReminder(null);
    reminderKeyRef.current = "";
    if (r) { try { await postRemindAck(child, r.session, r.case); } catch { /* noop */ } }
  }, [reminder, child, stopRing]);

  const mood = step && (step.type === "done" || step.type === "entertainment") ? "cheer" : "idle";
  const stepProps = { step, child, ten, voice, onComplete: handleComplete, registerAction: setAction };

  const stepKey = step ? `${step.session}-${step.step_index}` : "loading";
  let content = <div className="flow-loading">Đang tải... ⏳</div>;
  if (!loading && step) {
    if (step.type === "lesson") content = <LessonStep key={stepKey} {...stepProps} />;
    else if (step.type === "exercise") content = <ExerciseStep key={stepKey} {...stepProps} />;
    else if (step.type === "homework") content = <HomeworkStep key={stepKey} {...stepProps} />;
    else if (step.type === "break") content = <BreakStep key={stepKey} {...stepProps} />;
    else if (step.type === "entertainment") content = <EntertainmentStep key={stepKey} {...stepProps} />;
    else if (step.type === "music") content = <MusicStep key={stepKey} {...stepProps} />;
    else if (step.type === "reading") content = <ReadingStep key={stepKey} {...stepProps} />;
    else content = (
      <div className="content-card">
        <div className="ent-done-icon">🎊</div>
        <h2 className="step-title">Hôm nay con học rất ngoan!</h2>
        <p className="step-goal">Hẹn gặp lại con ở buổi học sau nhé.</p>
      </div>
    );
  }

  return (
    <div className={`flow-landscape child-${child} session-${step?.session || "morning"}`}>
      {celebrate && <Celebration onClose={() => setCelebrate(false)} />}

      {/* CONTENT (trái) */}
      <main className="flow-content">
        {reminder && (
          <div className="reminder-inline" role="alert">
            <div className="reminder-inline-msg">
              <span className="reminder-bell-ring">🔔</span>
              <span>{reminder.message}</span>
            </div>
            <button className="reminder-dismiss-btn" onClick={dismissReminder}>
              <span className="reminder-bell-off">🔕</span> Tắt lời nhắc
            </button>
          </div>
        )}
        {content}
      </main>

      {/* SIDEBAR (phải) */}
      <aside className="flow-sidebar">
        <ChildPhoto avatar={profile.avatar} ten={ten} />

        <div className={`sidebar-session-icon s-${step?.session || "morning"}`} title={step?.session_label}>
          {SESSION_EMOJI[step?.session] || "📅"}
        </div>

        {step && step.type !== "done" && (
          <SessionProgress
            vertical
            steps={stepsOf(step.session)}
            currentIndex={step.step_index}
          />
        )}

        <div className="sidebar-status">
          <SuriMascot speaking={voice.speaking} mood={mood} />
        </div>

        {/* Vùng nút bấm được: ngăn cách với phần trên + cách nhau tránh nhấn nhầm */}
        <div className="sidebar-controls">
          <button className="sidebar-replay" onClick={voice.replay}>
            <span className="tile-icon">🔁</span>
            <span className="tile-label">Nghe lại</span>
          </button>

          {(action?.buttons || []).map((b, i) =>
            b.to ? (
              <Link key={i} to={b.to} className={`btn-huge btn-${b.variant || "start"}`}>{b.label}</Link>
            ) : (
              <button
                key={i}
                className={`btn-huge btn-${b.variant || "start"}`}
                disabled={b.disabled}
                onClick={b.onClick}
              >
                {b.label}
              </button>
            )
          )}
        </div>
      </aside>
    </div>
  );
}
