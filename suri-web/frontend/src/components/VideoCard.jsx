const PLAYLIST_COLORS = {
  wolfoo:   { bg: "#dbeafe", icon: "🐺", label: "Wolfoo" },
  lego:     { bg: "#fef9c3", icon: "🧱", label: "Lego" },
  boonie:   { bg: "#dcfce7", icon: "🐻", label: "Boonie" },
  doraemon: { bg: "#ede9fe", icon: "🤖", label: "Doraemon" },
  ca_nhac:  { bg: "#fce7f3", icon: "🎵", label: "Ca nhạc" },
};

export default function VideoCard({ video, isPlaying, onClick, number }) {
  const { title, thumbnail_id, playlist } = video;
  const meta = PLAYLIST_COLORS[playlist] || { bg: "#f3f4f6", icon: "🎬", label: playlist };

  return (
    <button
      className={`video-card ${isPlaying ? "playing" : ""}`}
      onClick={() => onClick(video)}
      title={title}
    >
      {number != null && <span className="video-card-num">{number}</span>}
      <div className="video-card-thumb">
        {thumbnail_id ? (
          <img
            src={`https://img.youtube.com/vi/${thumbnail_id}/mqdefault.jpg`}
            alt={title}
            loading="lazy"
            onError={(e) => {
              e.target.style.display = "none";
              e.target.nextSibling.style.display = "flex";
            }}
          />
        ) : null}
        <div
          className="video-card-placeholder"
          style={{ background: meta.bg, display: thumbnail_id ? "none" : "flex" }}
        >
          <span className="placeholder-icon">{meta.icon}</span>
          <span className="placeholder-label">{meta.label}</span>
        </div>
        {isPlaying && <div className="playing-badge">▶ Đang xem</div>}
      </div>
      <div className="video-card-title">{title}</div>
    </button>
  );
}
