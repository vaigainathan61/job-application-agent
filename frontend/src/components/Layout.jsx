import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/", label: "Overview" },
  { to: "/jobs", label: "AI Job Search" },
  { to: "/resumes", label: "Resume Analyzer" },
  { to: "/documents", label: "Resume & Cover Letters" },
  { to: "/applications", label: "Application Tracker" },
  { to: "/interviews", label: "Interview Tracker" },
  { to: "/preferences", label: "Job Preferences" },
  { to: "/profile", label: "User Profile" },
  { to: "/settings", label: "AI Agent Settings" },
];

export default function Layout({ children, onLogout }) {
  const [dark, setDark] = useState(
    () => localStorage.getItem("theme") === "dark"
  );

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);

  return (
    <div className="min-h-screen bg-gray-100 dark:bg-gray-900 text-gray-900 dark:text-gray-100 flex">
      <aside className="w-64 shrink-0 bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700 p-4 flex flex-col gap-1">
        <h1 className="text-lg font-bold mb-4">AI Job Agent</h1>
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              `px-3 py-2 rounded-md text-sm ${
                isActive
                  ? "bg-blue-600 text-white"
                  : "hover:bg-gray-200 dark:hover:bg-gray-700"
              }`
            }
          >
            {item.label}
          </NavLink>
        ))}
        <div className="mt-auto flex flex-col gap-2 pt-4 border-t border-gray-200 dark:border-gray-700">
          <button
            onClick={() => setDark(!dark)}
            className="px-3 py-2 rounded-md text-sm hover:bg-gray-200 dark:hover:bg-gray-700 text-left"
          >
            {dark ? "Light theme" : "Dark theme"}
          </button>
          <button
            onClick={onLogout}
            className="px-3 py-2 rounded-md text-sm text-red-600 hover:bg-gray-200 dark:hover:bg-gray-700 text-left"
          >
            Logout
          </button>
        </div>
      </aside>
      <main className="flex-1 p-6 overflow-y-auto">{children}</main>
    </div>
  );
}
