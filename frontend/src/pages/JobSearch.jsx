import { useEffect, useState } from "react";
import { api } from "../api";

const inputClass =
  "px-3 py-2 rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800";
const buttonClass =
  "px-3 py-1.5 rounded-md bg-blue-600 text-white text-sm hover:bg-blue-700";

export default function JobSearch() {
  const [jobs, setJobs] = useState([]);
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState({
    source: "remotive",
    role: "",
    location: "",
    job_type: "",
  });
  const [importForm, setImportForm] = useState({ url: "", description_text: "" });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadJobs = (q = "") =>
    api(`/jobs${q ? `?q=${encodeURIComponent(q)}` : ""}`)
      .then(setJobs)
      .catch((err) => setError(err.message));

  useEffect(() => {
    loadJobs();
  }, []);

  const runSearch = async (event) => {
    event.preventDefault();
    setMessage("");
    setError("");
    try {
      const saved = await api("/jobs/search", {
        method: "POST",
        body: JSON.stringify(search),
      });
      setMessage(`${saved.length} new job(s) saved`);
      loadJobs();
    } catch (err) {
      setError(err.message);
    }
  };

  const importJob = async (event) => {
    event.preventDefault();
    setMessage("");
    setError("");
    try {
      await api("/jobs/import", {
        method: "POST",
        body: JSON.stringify(importForm),
      });
      setMessage("Job imported");
      setImportForm({ url: "", description_text: "" });
      loadJobs();
    } catch (err) {
      setError(err.message);
    }
  };

  const act = async (path, body) => {
    setMessage("");
    setError("");
    try {
      const result = await api(path, {
        method: "POST",
        body: JSON.stringify(body || {}),
      });
      setMessage(JSON.stringify(result));
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <h2 className="text-2xl font-bold">AI Job Search</h2>
      {message && <p className="text-green-600 break-all">{message}</p>}
      {error && <p className="text-red-600">{error}</p>}

      <form
        onSubmit={runSearch}
        className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 flex flex-wrap gap-3 items-end"
      >
        <label className="flex flex-col gap-1 text-sm">
          Source
          <select
            className={inputClass}
            value={search.source}
            onChange={(e) => setSearch({ ...search, source: e.target.value })}
          >
            <option value="remotive">Remotive</option>
            <option value="arbeitnow">Arbeitnow</option>
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Role
          <input
            className={inputClass}
            placeholder="Python Developer"
            value={search.role}
            onChange={(e) => setSearch({ ...search, role: e.target.value })}
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Location
          <input
            className={inputClass}
            placeholder="Bengaluru"
            value={search.location}
            onChange={(e) => setSearch({ ...search, location: e.target.value })}
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Job type
          <input
            className={inputClass}
            placeholder="Full-time"
            value={search.job_type}
            onChange={(e) => setSearch({ ...search, job_type: e.target.value })}
          />
        </label>
        <button className={buttonClass} type="submit">
          Search
        </button>
      </form>

      <form
        onSubmit={importJob}
        className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 flex flex-col gap-3"
      >
        <h3 className="font-semibold">Import from a job portal (LinkedIn, Indeed, Naukri…)</h3>
        <input
          className={inputClass}
          placeholder="Job posting URL"
          value={importForm.url}
          onChange={(e) => setImportForm({ ...importForm, url: e.target.value })}
          required
        />
        <textarea
          className={inputClass}
          placeholder="Paste the job posting text here"
          rows={4}
          value={importForm.description_text}
          onChange={(e) =>
            setImportForm({ ...importForm, description_text: e.target.value })
          }
          required
        />
        <button className={buttonClass} type="submit" self-start>
          Import with AI
        </button>
      </form>

      <div className="flex gap-2">
        <input
          className={inputClass}
          placeholder="Filter jobs by title or company"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button className={buttonClass} onClick={() => loadJobs(query)}>
          Filter
        </button>
      </div>

      <div className="flex flex-col gap-2">
        {jobs.map((job) => (
          <div
            key={job.id}
            className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 flex flex-wrap items-center gap-3"
          >
            <div className="flex-1 min-w-52">
              <p className="font-semibold">{job.job_title}</p>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                {job.company_name} · {job.location || "Location n/a"} · {job.source}
              </p>
            </div>
            <button className={buttonClass} onClick={() => act(`/jobs/${job.id}/score`)}>
              Quick ATS score
            </button>
            <button className={buttonClass} onClick={() => act(`/jobs/${job.id}/match`)}>
              AI match
            </button>
            <button
              className={buttonClass}
              onClick={() => act("/applications", { job_id: job.id })}
            >
              Track application
            </button>
          </div>
        ))}
        {jobs.length === 0 && (
          <p className="text-gray-500">No jobs yet. Run a search or import one.</p>
        )}
      </div>
    </div>
  );
}
