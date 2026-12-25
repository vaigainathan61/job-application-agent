import { useEffect, useState } from "react";
import { api, downloadFile } from "../api";

const inputClass =
  "px-3 py-2 rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 w-full";
const buttonClass =
  "px-3 py-1.5 rounded-md bg-blue-600 text-white text-sm hover:bg-blue-700";

export default function Documents() {
  const [jobs, setJobs] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [tailored, setTailored] = useState([]);
  const [covers, setCovers] = useState([]);
  const [selection, setSelection] = useState({ job_id: "", resume_id: "" });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = () => {
    Promise.all([
      api("/jobs"),
      api("/resumes/me"),
      api("/documents/tailored-resumes"),
      api("/documents/cover-letters"),
    ])
      .then(([jobsData, resumesData, tailoredData, coversData]) => {
        setJobs(jobsData);
        setResumes(resumesData);
        setTailored(tailoredData);
        setCovers(coversData);
      })
      .catch((err) => setError(err.message));
  };

  useEffect(load, []);

  const generate = async (kind) => {
    setMessage("");
    setError("");
    if (!selection.job_id) {
      setError("Select a job first");
      return;
    }
    try {
      await api(`/documents/${kind}`, {
        method: "POST",
        body: JSON.stringify(selection),
      });
      setMessage(`${kind === "tailored-resume" ? "Tailored resume" : "Cover letter"} generated`);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const download = (kind, id, format, name) =>
    downloadFile(`/documents/${kind}/${id}/download${format ? `?format=${format}` : ""}`, name)
      .catch((err) => setError(err.message));

  return (
    <div className="flex flex-col gap-6">
      <h2 className="text-2xl font-bold">Resume Builder & Cover Letter Generator</h2>
      {message && <p className="text-green-600">{message}</p>}
      {error && <p className="text-red-600">{error}</p>}

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 flex flex-col gap-3">
        <select
          className={inputClass}
          value={selection.job_id}
          onChange={(e) => setSelection({ ...selection, job_id: e.target.value })}
        >
          <option value="">Select a job</option>
          {jobs.map((job) => (
            <option key={job.id} value={job.id}>
              {job.job_title} — {job.company_name}
            </option>
          ))}
        </select>
        <select
          className={inputClass}
          value={selection.resume_id}
          onChange={(e) => setSelection({ ...selection, resume_id: e.target.value })}
        >
          <option value="">Latest resume</option>
          {resumes.map((resume) => (
            <option key={resume.id} value={resume.id}>
              {resume.original_filename}
            </option>
          ))}
        </select>
        <div className="flex gap-2">
          <button className={buttonClass} onClick={() => generate("tailored-resume")}>
            Generate tailored resume (PDF + DOCX)
          </button>
          <button className={buttonClass} onClick={() => generate("cover-letter")}>
            Generate cover letter (PDF)
          </button>
        </div>
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4">
        <h3 className="font-semibold mb-2">Generated tailored resumes</h3>
        {tailored.map((doc) => (
          <div key={doc.id} className="flex items-center gap-3 py-1 text-sm">
            <span className="flex-1">
              Job #{doc.job_id} · {new Date(doc.created_at).toLocaleString()}
            </span>
            <button className={buttonClass} onClick={() => download("tailored-resumes", doc.id, "pdf", `tailored_resume_${doc.id}.pdf`)}>
              PDF
            </button>
            <button className={buttonClass} onClick={() => download("tailored-resumes", doc.id, "docx", `tailored_resume_${doc.id}.docx`)}>
              DOCX
            </button>
          </div>
        ))}
        {tailored.length === 0 && <p className="text-gray-500 text-sm">None yet.</p>}
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4">
        <h3 className="font-semibold mb-2">Generated cover letters</h3>
        {covers.map((doc) => (
          <div key={doc.id} className="flex items-center gap-3 py-1 text-sm">
            <span className="flex-1">
              Job #{doc.job_id} · {new Date(doc.created_at).toLocaleString()}
            </span>
            <button className={buttonClass} onClick={() => download("cover-letters", doc.id, null, `cover_letter_${doc.id}.pdf`)}>
              PDF
            </button>
          </div>
        ))}
        {covers.length === 0 && <p className="text-gray-500 text-sm">None yet.</p>}
      </div>
    </div>
  );
}
