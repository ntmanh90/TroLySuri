// Mascot Suri: nói (talking) / vui (cheer) / chờ (idle) + nút Nghe lại
export default function SuriMascot({ speaking, mood = "idle", text, onReplay }) {
  const face = speaking ? "🗣️" : mood === "cheer" ? "🤩" : "🙂";
  return (
    <div className="suri-mascot">
      <div className={`suri-face ${speaking ? "talking" : ""}`}>{face}</div>
      {text && <div className="suri-bubble">{text}</div>}
      {onReplay && (
        <button className="suri-replay" onClick={onReplay}>🔁 Nghe lại</button>
      )}
    </div>
  );
}
