import { useState, useEffect } from "react";

// Ảnh đại diện người học (từ hồ sơ). Chưa có ảnh thì hiện emoji thay thế.
export default function ChildPhoto({ avatar, ten, className = "sidebar-photo" }) {
  const [err, setErr] = useState(false);
  useEffect(() => { setErr(false); }, [avatar]);

  if (!avatar || err) {
    return <div className={`${className} placeholder`}>🧒</div>;
  }
  return (
    <img
      className={className}
      src={avatar}
      alt={ten}
      onError={() => setErr(true)}
    />
  );
}
