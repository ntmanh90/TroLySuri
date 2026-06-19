import { useState } from "react";
import HomePage from "./pages/HomePage";
import LearningPage from "./pages/LearningPage";
import EntertainmentPage from "./pages/EntertainmentPage";
import "./App.css";

const PAGES = { HOME: "home", LEARNING: "learning", ENTERTAINMENT: "entertainment" };

export default function App() {
  const [page, setPage] = useState(PAGES.HOME);
  const [params, setParams] = useState({});

  const nav = (p, extra = {}) => { setPage(p); setParams(extra); };

  return (
    <div className="app-container">
      {page === PAGES.HOME && (
        <HomePage
          onStartLearning={(child, subject) => nav(PAGES.LEARNING, { child, subject })}
          onOpenEntertainment={() => nav(PAGES.ENTERTAINMENT)}
        />
      )}

      {page === PAGES.LEARNING && (
        <LearningPage
          child={params.child}
          subject={params.subject}
          onDone={({ goEntertainment }) =>
            goEntertainment ? nav(PAGES.ENTERTAINMENT) : nav(PAGES.HOME)
          }
          onBack={() => nav(PAGES.HOME)}
        />
      )}

      {page === PAGES.ENTERTAINMENT && (
        <EntertainmentPage onHome={() => nav(PAGES.HOME)} />
      )}
    </div>
  );
}
