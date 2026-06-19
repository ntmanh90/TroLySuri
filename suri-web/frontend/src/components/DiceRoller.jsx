import { useState } from "react";

const DICE_FACES = ["⚀", "⚁", "⚂", "⚃", "⚄", "⚅"];

export default function DiceRoller({ children, onResult }) {
  const [rolling, setRolling] = useState(false);
  const [face, setFace] = useState(null);
  const [winner, setWinner] = useState(null);

  const roll = () => {
    if (rolling) return;
    setRolling(true);
    setWinner(null);

    let count = 0;
    const interval = setInterval(() => {
      setFace(DICE_FACES[Math.floor(Math.random() * 6)]);
      count++;
      if (count >= 10) {
        clearInterval(interval);
        const result = Math.random() < 0.5 ? children[0] : children[1];
        setFace(DICE_FACES[Math.floor(Math.random() * 6)]);
        setWinner(result);
        setRolling(false);
        onResult?.(result);
      }
    }, 80);
  };

  return (
    <div className="dice-roller">
      <div className={`dice-face ${rolling ? "rolling" : ""}`}>{face || "🎲"}</div>
      {winner && (
        <div className="dice-result">
          <strong>{winner}</strong> xem trước!
        </div>
      )}
      <button className="btn-dice" onClick={roll} disabled={rolling}>
        {rolling ? "Đang tung..." : "🎲 Tung xúc xắc"}
      </button>
    </div>
  );
}
