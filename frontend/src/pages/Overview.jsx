import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api";
import StatCard from "../components/StatCard";

const STATUSES = [
  "Saved",
  "Ready to Apply",
  "Applied",
  "Assessment",
  "Interview",
  "Rejected",
  "Offer",
  "Withdrawn",
];

export default function Overview() {
  const [jobs, setJobs] = useState([]);
  const [applications, setApplications] = useState([]);
  const [analyses, setAnalyses] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api("/jobs"), api("/applications"), api("/ai/analyses")])
      .then(([jobsData, applicationsData, analysesData]) => {
        setJobs(jobsData);
        setApplications(applicationsData);
        setAnalyses(analysesData);
      })
      .catch((err) => setError(err.message));
  }, []);

  const countBy = (status) =>
    applications.filter((a) => a.status === status).length;
  const scores = analyses.map((a) => a.ats_score).filter((s) => s != null);
  const avgScore = scores.length
    ? (scores.reduce((sum, s) => sum + s, 0) / scores.length).toFixed(1)
    : "—";

  const chartData = STATUSES.map((status) => ({
    status,
    count: countBy(status),
  })).filter((entry) => entry.count > 0);

  return (
    <div className="flex flex-col gap-6">
      <h2 className="text-2xl font-bold">Overview</h2>
      {error && <p className="text-red-600">{error}</p>}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard title="Total Jobs Found" value={jobs.length} />
        <StatCard title="Jobs Matched (AI)" value={analyses.length} />
        <StatCard title="Applications Submitted" value={countBy("Applied")} />
        <StatCard
          title="Applications Pending"
          value={countBy("Saved") + countBy("Ready to Apply")}
        />
        <StatCard title="Interviews" value={countBy("Interview")} />
        <StatCard title="Rejected" value={countBy("Rejected")} />
        <StatCard title="Offers" value={countBy("Offer")} />
        <StatCard title="ATS Average Score" value={avgScore} />
      </div>
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 h-80">
        <h3 className="font-semibold mb-4">Applications by status</h3>
        {chartData.length === 0 ? (
          <p className="text-gray-500">No applications tracked yet.</p>
        ) : (
          <ResponsiveContainer width="100%" height="85%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="status" />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="count" fill="#2563eb" />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
