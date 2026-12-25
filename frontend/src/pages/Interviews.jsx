import { useEffect, useState } from "react";
import { api } from "../api";

export default function Interviews() {
  const [applications, setApplications] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api("/applications"), api("/jobs")])
      .then(([applicationsData, jobsData]) => {
        setApplications(applicationsData);
        setJobs(jobsData);
      })
      .catch((err) => setError(err.message));
  }, []);

  const jobTitle = (jobId) => {
    const job = jobs.find((j) => j.id === jobId);
    return job ? `${job.job_title} — ${job.company_name}` : `Job #${jobId}`;
  };

  const tracked = applications.filter(
    (a) => a.interview_date || ["Assessment", "Interview", "Offer"].includes(a.status)
  );

  return (
    <div className="flex flex-col gap-6">
      <h2 className="text-2xl font-bold">Interview Tracker</h2>
      {error && <p className="text-red-600">{error}</p>}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left border-b border-gray-200 dark:border-gray-700">
              <th className="p-3">Job</th>
              <th className="p-3">Status</th>
              <th className="p-3">Interview date</th>
              <th className="p-3">Notes</th>
            </tr>
          </thead>
          <tbody>
            {tracked.map((application) => (
              <tr key={application.id} className="border-b border-gray-100 dark:border-gray-700">
                <td className="p-3">{jobTitle(application.job_id)}</td>
                <td className="p-3">{application.status}</td>
                <td className="p-3">
                  {application.interview_date
                    ? new Date(application.interview_date).toLocaleString()
                    : "Not scheduled"}
                </td>
                <td className="p-3">{application.notes || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {tracked.length === 0 && (
          <p className="text-gray-500 p-4">No interviews or assessments tracked yet.</p>
        )}
      </div>
    </div>
  );
}
