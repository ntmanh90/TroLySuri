// Tab chuyên mục giải trí (nằm ngang): ảnh nhỏ + số + tên. Bé bấm để mở danh sách video.
export default function TopicTab({ topic, active, onClick }) {
  const { id, number, name, image } = topic;
  return (
    <button
      className={`ent-tab ${active ? "active" : ""}`}
      onClick={() => onClick(id)}
      title={name}
    >
      <div className="ent-tab-thumb">
        {image ? (
          <img
            src={image}
            alt={name}
            loading="lazy"
            onError={(e) => {
              e.target.style.display = "none";
              e.target.nextSibling.style.display = "flex";
            }}
          />
        ) : null}
        <div
          className="ent-tab-placeholder"
          style={{ display: image ? "none" : "flex" }}
        >
          <span className="placeholder-icon">🎬</span>
        </div>
      </div>
      <span className="ent-tab-label">
        <span className="ent-tab-num">{number}</span>
        <span className="ent-tab-name">{name}</span>
      </span>
    </button>
  );
}
