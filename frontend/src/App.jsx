import { useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { clearToken, getToken, setToken } from "./api";
import Layout from "./components/Layout";
import Applications from "./pages/Applications";
import Documents from "./pages/Documents";
import Interviews from "./pages/Interviews";
import JobSearch from "./pages/JobSearch";
import Login from "./pages/Login";
import Overview from "./pages/Overview";
import Preferences from "./pages/Preferences";
import Profile from "./pages/Profile";
import Resumes from "./pages/Resumes";
import Settings from "./pages/Settings";

export default function App() {
  const [token, setTokenState] = useState(getToken());

  const handleLogin = (newToken) => {
    setToken(newToken);
    setTokenState(newToken);
  };

  const handleLogout = () => {
    clearToken();
    setTokenState(null);
  };

  return (
    <BrowserRouter>
      {token ? (
        <Layout onLogout={handleLogout}>
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/jobs" element={<JobSearch />} />
            <Route path="/resumes" element={<Resumes />} />
            <Route path="/documents" element={<Documents />} />
            <Route path="/applications" element={<Applications />} />
            <Route path="/interviews" element={<Interviews />} />
            <Route path="/preferences" element={<Preferences />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/" />} />
          </Routes>
        </Layout>
      ) : (
        <Login onLogin={handleLogin} />
      )}
    </BrowserRouter>
  );
}
