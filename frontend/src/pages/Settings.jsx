import { useState } from "react";

const inputClass =
  "px-3 py-2 rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 w-full";

export default function Settings() {
  const [settings, setSettings] = useState(() => {
    try {
      return {
        daily_application_limit: 5,
        auto_search_enabled: true,
        auto_apply_enabled: false,
        ...JSON.parse(localStorage.getItem("agentSettings") || "{}"),
      };
    } catch {
      return { daily_application_limit: 5, auto_search_enabled: true, auto_apply_enabled: false };
    }
  });
  const [saved, setSaved] = useState(false);

  const save = (event) => {
    event.preventDefault();
    localStorage.setItem("agentSettings", JSON.stringify(settings));
    setSaved(true);
  };

  return (
    <div className="flex flex-col gap-6 max-w-2xl">
      <h2 className="text-2xl font-bold">AI Agent Settings</h2>
      {saved && <p className="text-green-600">Settings saved.</p>}
      <form onSubmit={save} className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 flex flex-col gap-4">
        <label className="flex flex-col gap-1 text-sm">
          Daily application limit
          <input
            type="number"
            min={1}
            max={50}
            className={inputClass}
            value={settings.daily_application_limit}
            onChange={(e) =>
              setSettings({ ...settings, daily_application_limit: Number(e.target.value) })
            }
          />
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={settings.auto_search_enabled}
            onChange={(e) =>
              setSettings({ ...settings, auto_search_enabled: e.target.checked })
            }
          />
          Enable automatic morning job search
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={settings.auto_apply_enabled}
            onChange={(e) =>
              setSettings({ ...settings, auto_apply_enabled: e.target.checked })
            }
          />
          Enable automatic applications
        </label>
        <p className="text-xs text-gray-500">
          Note: submissions always require explicit approval in the Application
          Tracker, regardless of this setting. CAPTCHA or MFA always pauses the agent.
        </p>
        <button
          type="submit"
          className="px-3 py-2 rounded-md bg-blue-600 text-white hover:bg-blue-700 self-start"
        >
          Save settings
        </button>
      </form>
    </div>
  );
}
