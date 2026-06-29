import { Routes, Route, Navigate } from "react-router-dom";
import DashboardPage from "./pages/DashboardPage";
import ChildFlowPage from "./pages/ChildFlowPage";
import AdminPage from "./pages/AdminPage";
import "./App.css";

export default function App() {
  return (
    <div className="app-container">
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="/:child" element={<ChildFlowPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}
