import { useState } from "react";

const inputClass =
  "px-3 py-2 rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 w-full";

const DEFAULT_PREFERENCES = {
  roles: "Data Analyst, Data Engineer, Python Developer, Software Developer",
  experience: "Fresher, 0-2 years",
  locations: "Bengaluru, Chennai, Hyderabad, Pune, Remote",
  job_types: "Full-time, Internship",
  salary: "3-8 LPA",
  work_modes: "Remote, Hybrid, On-site",
};

export default function Preferences() {
  const [preferences, setPreferences] = useState(() => {
    try {
      return {
        ...DEFAULT_PREFERENCES,
        ...JSON.parse(localStorage.getItem("jobPreferences") || "{}"),
      };
    } catch {
      return DEFAULT_PREFERENCES;
    }
  });
  const [saved, setSaved] = useState(false);

  const update = (field) => (event) => {
    setSaved(false);
    setPreferences({ ...preferences, [field]: event.target.value });
  };

  const save = (event) => {
    event.preventDefault();
    localStorage.setItem("jobPreferences", JSON.stringify(preferences));
    setSaved(true);
  };

  const fields = [
    ["roles", "Job roles"],
    ["experience", "Experience"],
    ["locations", "Locations"],
    ["job_types", "Job types"],
    ["salary", "Salary range"],
    ["work_modes", "Work modes"],
  ];

  return (
    <div className="flex flex-col gap-6 max-w-2xl">
      <h2 className="text-2xl font-bold">Job Preferences</h2>
      <p className="text-sm text-gray-500">
        These preferences guide future automated job searches (Phase 10 scheduler).
      </p>
      {saved && <p className="text-green-600">Preferences saved.</p>}
      <form onSubmit={save} className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 flex flex-col gap-3">
        {fields.map(([field, label]) => (
          <label key={field} className="flex flex-col gap-1 text-sm">
            {label}
            <input
              className={inputClass}
              value={preferences[field]}
              onChange={update(field)}
            />
          </label>
        ))}
        <button
          type="submit"
          className="px-3 py-2 rounded-md bg-blue-600 text-white hover:bg-blue-700 self-start"
        >
          Save preferences
        </button>
      </form>
    </div>
  );
}
