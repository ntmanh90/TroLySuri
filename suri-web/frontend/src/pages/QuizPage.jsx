import { useEffect, useState } from "react";
import { generateQuiz, submitQuiz } from "../api/learningApi";
import QuizCard from "../components/QuizCard";

export default function QuizPage({ child, subject, topicId, topicName, onFinish, onBack }) {
  const [questions, setQuestions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [firstAttempts, setFirstAttempts] = useState([]);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    generateQuiz(child, subject, topicId)
      .then((data) => {
        setQuestions(data.questions);
        setFirstAttempts(new Array(data.questions.length).fill(-1));
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [child, subject, topicId]);

  const handleAnswer = (chosenIdx, isCorrectFirstTry) => {
    setFirstAttempts((prev) => {
      const next = [...prev];
      // Only record first attempt (ignore if already set)
      if (next[currentIdx] === -1) {
        next[currentIdx] = isCorrectFirstTry ? chosenIdx : -1;
      }
      return next;
    });

    // Auto advance after correct answer
    setTimeout(() => {
      if (currentIdx < questions.length - 1) {
        setCurrentIdx((i) => i + 1);
      } else {
        handleSubmit();
      }
    }, 900);
  };

  const handleSubmit = async () => {
    if (submitting) return;
    setSubmitting(true);
    try {
      const result = await submitQuiz(child, subject, topicId, firstAttempts);
      onFinish(result);
    } catch (e) {
      setError(e.message);
      setSubmitting(false);
    }
  };

  if (loading) return <div className="center-msg">Suri đang tạo bài kiểm tra... ⏳</div>;
  if (error) return <div className="center-msg error">Lỗi: {error}<br /><button onClick={onBack}>← Quay lại</button></div>;
  if (submitting) return <div className="center-msg">Đang tính điểm... 🧮</div>;
  if (!questions.length) return <div className="center-msg">Không có câu hỏi nào.</div>;

  return (
    <div className="quiz-page">
      <button className="btn-back" onClick={onBack}>← Quay lại</button>
      <h2 className="quiz-title">📝 {topicName}</h2>
      <QuizCard
        key={currentIdx}
        question={questions[currentIdx]}
        questionIndex={currentIdx}
        total={questions.length}
        onAnswer={handleAnswer}
      />
    </div>
  );
}
