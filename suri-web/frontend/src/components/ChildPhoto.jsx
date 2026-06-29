import { useState } from "react";

// Ảnh bé. Chưa có file ảnh thì hiện emoji thay thế.
export default function ChildPhoto({ child, ten, className = "sidebar-photo" }) {
  const [err, setErr] = useState(false);
  const emoji = child === "khoi" ? "👦" : "👧";

  if (err) {
    return <div className={`${className} placeholder`}>{emoji}</div>;
  }
  return (
    <img
      className={className}
      src={`/images/tuan-${child}.png`}
      alt={ten}
      onError={() => setErr(true)}
    />
  );
}
