import { useEffect, useState } from "react";
import { api } from "../api";

const buttonClass =
  "px-3 py-1.5 rounded-md bg-blue-600 text-white text-sm hover:bg-blue-700";

const STATUS_COLORS = {
  Applied: "bg-green-100 text-green-800",
  Rejected: "bg-red-100 text-red-800",
  Interview: "bg-purple-100 text-purple-800",
  Offer: "bg-yellow-100 text-yellow-800",
  "Ready to Apply": "bg-blue-100 text-blue-800",
};

export default function Applications() {
  const [applications, setApplications] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = () => {
    Promise.all([api("/applications"), api("/jobs")])
      .then(([applicationsData, jobsData]) => {
        setApplications(applicationsData);
        setJobs(jobsData);
      })
      .catch((err) => setError(err.message));
  };

  useEffect(load, []);

  const jobTitle = (jobId) => {
    const job = jobs.find((j) => j.id === jobId);
    return job ? `${job.job_title} — ${job.company_name}` : `Job #${jobId}`;
  };

  const act = async (path, confirmMessage) => {
    setMessage("");
    setError("");
    if (confirmMessage && !window.confirm(confirmMessage)) return;
    try {
      const result = await api(path, { method: "POST" });
      setMessage(JSON.stringify(result));
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <h2 className="text-2xl font-bold">Application Tracker</h2>
      {message && <p className="text-green-600 break-all">{message}</p>}
      {error && <p className="text-red-600">{error}</p>}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left border-b border-gray-200 dark:border-gray-700">
              <th className="p-3">Job</th>
              <th className="p-3">Status</th>
              <th className="p-3">Applied at</th>
              <th className="p-3">Notes</th>
              <th className="p-3">Automation</th>
            </tr>
          </thead>
          <tbody>
            {applications.map((application) => (
              <tr key={application.id} className="border-b border-gray-100 dark:border-gray-700">
                <td className="p-3">{jobTitle(application.job_id)}</td>
                <td className="p-3">
                  <span
                    className={`px-2 py-1 rounded-full text-xs ${
                      STATUS_COLORS[application.status] || "bg-gray-100 text-gray-800"
                    }`}
                  >
                    {application.status}
                  </span>
                </td>
                <td className="p-3">
                  {application.applied_at
                    ? new Date(application.applied_at).toLocaleString()
                    : "—"}
                </td>
                <td className="p-3 max-w-xs truncate" title={application.notes}>
                  {application.notes || "—"}
                </td>
                <td className="p-3">
                  {application.status !== "Applied" && (
                    <div className="flex gap-2">
                      <button
                        className={buttonClass}
                        onClick={() => act(`/automation/applications/${application.id}/preview`)}
                      >
                        Preview form
                      </button>
                      <button
                        className={buttonClass}
                        onClick={() =>
                          act(
                            `/automation/applications/${application.id}/submit`,
                            "Authorize submission of this application? This will actually submit the form."
                          )
                        }
                      >
                        Submit (authorized)
                      </button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {applications.length === 0 && (
          <p className="text-gray-500 p-4">No applications tracked yet. Add one from Job Search.</p>
        )}
      </div>
    </div>
  );
}
