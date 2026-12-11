import { Routes, Route, Navigate } from "react-router-dom";
import { AppLayout } from "./layouts/AppLayout";
import { ChatPage } from "./pages/ChatPage";
import { DashboardPage } from "./pages/DashboardPage";
import { PerformancePage } from "./pages/PerformancePage";
import { ArchitecturePage } from "./pages/ArchitecturePage";
import { SettingsPage } from "./pages/SettingsPage";
import { FlightRecorderPage } from "./pages/FlightRecorderPage";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<ChatPage />} />
        <Route path="/chat/:conversationId" element={<ChatPage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/flight-recorder" element={<FlightRecorderPage />} />
        <Route path="/performance" element={<PerformancePage />} />
        <Route path="/architecture" element={<ArchitecturePage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
