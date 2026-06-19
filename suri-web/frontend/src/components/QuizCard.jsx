import { useState } from "react";
import { useSpeechSynthesis } from "../hooks/useSpeechSynthesis";

const OPTION_LABELS = ["A", "B", "C", "D"];

export default function QuizCard({ question, questionIndex, total, onAnswer }) {
  const [selected, setSelected] = useState(null);
  const [showHint, setShowHint] = useState(false);
  const [firstAttempt, setFirstAttempt] = useState(true);
  const { speak } = useSpeechSynthesis();

  const handleSelect = (idx) => {
    if (selected === question.correct_index) return; // already correct

    const isCorrect = idx === question.correct_index;

    if (firstAttempt) {
      setFirstAttempt(false);
      setSelected(idx);
      onAnswer(idx, isCorrect); // report first-attempt result
    } else {
      setSelected(idx);
    }

    if (isCorrect) {
      speak("Đúng rồi! Tiếp theo nào.");
      setTimeout(() => {
        setSelected(null);
        setShowHint(false);
        setFirstAttempt(true);
      }, 800);
    } else {
      setShowHint(true);
      speak(question.hint);
    }
  };

  const btnClass = (idx) => {
    if (selected === null) return "option-btn";
    if (idx === question.correct_index && selected === idx) return "option-btn correct";
    if (idx === selected) return "option-btn wrong";
    return "option-btn";
  };

  return (
    <div className="quiz-card">
      <div className="quiz-progress">
        Câu {questionIndex + 1} / {total}
        <div className="progress-bar">
          <div
            className="progress-fill"
            style={{ width: `${((questionIndex) / total) * 100}%` }}
          />
        </div>
      </div>

      <p className="quiz-stem">{question.stem}</p>

      <div className="options-grid">
        {question.options.map((opt, idx) => (
          <button
            key={idx}
            className={btnClass(idx)}
            onClick={() => handleSelect(idx)}
          >
            <span className="option-label">{OPTION_LABELS[idx]}</span>
            <span>{opt}</span>
          </button>
        ))}
      </div>

      {showHint && (
        <div className="hint-box">
          <span className="hint-icon">💡</span>
          <span>{question.hint}</span>
          <button className="hint-speak-btn" onClick={() => speak(question.hint)}>
            🔊
          </button>
        </div>
      )}
    </div>
  );
}
