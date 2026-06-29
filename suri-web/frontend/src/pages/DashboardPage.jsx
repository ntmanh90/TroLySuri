import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getDashboard } from "../api/learningApi";
import ChildPhoto from "../components/ChildPhoto";
import SessionProgress from "../components/SessionProgress";

const SESSION_EMOJI = { morning: "🌅", afternoon: "☀️", evening: "🌙" };

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  const load = () => {
    getDashboard().then(setData).catch((e) => setError(String(e)));
  };

  useEffect(load, []);

  if (error) return <div className="dash-loading">Lỗi tải dữ liệu: {error}</div>;
  if (!data) return <div className="dash-loading">Đang tải... ⏳</div>;

  return (
    <div className="dash">
      <header className="dash-header">
        <h1>🌟 SURI · Bảng theo dõi</h1>
        <div className="dash-session">
          {SESSION_EMOJI[data.session]} {data.session_label}
        </div>
        <Link to="/admin" className="dash-admin-link">⚙️ Quản lý</Link>
      </header>
      <p className="dash-note">Trang này dành cho bố mẹ. Mỗi bé học bằng đường link riêng: <b>/khoi</b> và <b>/khoa</b>.</p>

      <div className="dash-cards">
        {data.children.map((c) => (
          <div key={c.child} className={`dash-card child-${c.child}`}>
            <div className="dash-card-head">
              <ChildPhoto child={c.child} ten={c.label} className="dash-card-photo" />
              <div>
                <div className="dash-card-name">{c.label}</div>
                <div className="dash-card-grade">Lớp {c.grade}</div>
              </div>
            </div>

            <div className="dash-card-status">
              {c.entertainment_unlocked
                ? "🎉 Đã xong bài — được giải trí!"
                : `📍 ${c.current_step_label}`}
            </div>

            <div className="dash-subjects">
              {c.subjects.map((s) => (
                <div key={s.subject} className="dash-subject">
                  <span className="dash-subject-name">{s.label}</span>
                  <span className="dash-subject-num">
                    Bài {s.planned_number}/{s.total} · xong {s.completed_number}
                  </span>
                </div>
              ))}
            </div>

            <div className="dash-sessions">
              <div className="dash-sessions-title">📅 Hôm nay theo từng buổi</div>
              {c.sessions.map((s) => (
                <div
                  key={s.session}
                  className={`dash-session-row ${s.is_current ? "current" : ""} ${s.done ? "done" : ""}`}
                >
                  <div className="dash-session-head">
                    <span className="dash-session-emoji">{SESSION_EMOJI[s.session]}</span>
                    <span className="dash-session-name">{s.session_label}</span>
                    <span className="dash-session-stat">{s.status_label}</span>
                  </div>
                  <SessionProgress steps={s.steps} currentIndex={s.step_index} vertical={false} />
                </div>
              ))}
            </div>

            <Link to={`/${c.child}`} className="btn-huge btn-start">🖥️ Mở màn hình của bé</Link>
          </div>
        ))}
      </div>

      <div className="dash-log">
        <div className="dash-log-title">🔔 Nhật ký nhắc hôm nay</div>
        {(!data.reminder_log || data.reminder_log.length === 0) ? (
          <p className="dash-log-empty">Hôm nay chưa có lời nhắc nào.</p>
        ) : (
          <div className="dash-log-list">
            {data.reminder_log.map((e, i) => (
              <div key={i} className={`dash-log-row case-${e.case}`}>
                <span className="dash-log-time">{e.time}</span>
                <span className="dash-log-child">{e.child_label}</span>
                <span className="dash-log-case">{e.case_label}{e.count ? ` (lần ${e.count})` : ""}</span>
                <span className="dash-log-msg">{e.message}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      <button className="dash-refresh" onClick={load}>🔄 Làm mới</button>
    </div>
  );
}
