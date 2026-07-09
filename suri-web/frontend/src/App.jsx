import { Routes, Route, Navigate } from "react-router-dom";
import DashboardPage from "./pages/DashboardPage";
import ChildFlowPage from "./pages/ChildFlowPage";
import AdminPage from "./pages/AdminPage";
import "./App.css";

export default function App() {
  return (
    <div className="app-container">
      <Routes>
        <Route path="/" element={<ChildFlowPage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="/tong-quan" element={<DashboardPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}
