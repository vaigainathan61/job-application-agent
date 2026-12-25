import { useEffect, useState } from "react";
import { api } from "../api";

const inputClass =
  "px-3 py-2 rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 w-full";
const buttonClass =
  "px-3 py-1.5 rounded-md bg-blue-600 text-white text-sm hover:bg-blue-700";

export default function Resumes() {
  const [resumes, setResumes] = useState([]);
  const [file, setFile] = useState(null);
  const [analysisForm, setAnalysisForm] = useState({
    job_title: "",
    job_description: "",
    resume_id: "",
  });
  const [analysis, setAnalysis] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadResumes = () =>
    api("/resumes/me").then(setResumes).catch((err) => setError(err.message));

  useEffect(() => {
    loadResumes();
  }, []);

  const upload = async (event) => {
    event.preventDefault();
    if (!file) return;
    setMessage("");
    setError("");
    const body = new FormData();
    body.append("file", file);
    try {
      await api("/resumes/upload", { method: "POST", body });
      setMessage("Resume uploaded and text extracted");
      setFile(null);
      loadResumes();
    } catch (err) {
      setError(err.message);
    }
  };

  const parseResume = async (resumeId) => {
    setMessage("");
    setError("");
    try {
      const result = await api(`/ai/parse-resume/${resumeId}`, {
        method: "POST",
      });
      setMessage(`Profile extracted: ${JSON.stringify(result.profile)}`);
      loadResumes();
    } catch (err) {
      setError(err.message);
    }
  };

  const analyze = async (event) => {
    event.preventDefault();
    setMessage("");
    setError("");
    try {
      const result = await api("/ai/analyze", {
        method: "POST",
        body: JSON.stringify(analysisForm),
      });
      setAnalysis(result);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <h2 className="text-2xl font-bold">Resume Analyzer</h2>
      {message && <p className="text-green-600 break-all">{message}</p>}
      {error && <p className="text-red-600">{error}</p>}

      <form
        onSubmit={upload}
        className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 flex gap-3 items-center"
      >
        <input
          type="file"
          accept=".pdf,.docx"
          onChange={(e) => setFile(e.target.files[0])}
        />
        <button className={buttonClass} type="submit">
          Upload resume
        </button>
      </form>

      <div className="flex flex-col gap-2">
        {resumes.map((resume) => (
          <div
            key={resume.id}
            className="bg-white dark:bg-gray-800 rounded-lg shadow p-4"
          >
            <div className="flex items-center gap-3">
              <div className="flex-1">
                <p className="font-semibold">{resume.original_filename}</p>
                <p className="text-sm text-gray-500">
                  {resume.file_type.toUpperCase()} · uploaded{" "}
                  {new Date(resume.created_at).toLocaleString()}
                </p>
              </div>
              <button className={buttonClass} onClick={() => parseResume(resume.id)}>
                Extract profile with AI
              </button>
            </div>
            {resume.parsed_data && (
              <pre className="mt-3 text-xs bg-gray-100 dark:bg-gray-900 p-3 rounded overflow-x-auto">
                {JSON.stringify(resume.parsed_data, null, 2)}
              </pre>
            )}
          </div>
        ))}
        {resumes.length === 0 && (
          <p className="text-gray-500">No resumes uploaded yet.</p>
        )}
      </div>

      <form
        onSubmit={analyze}
        className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 flex flex-col gap-3"
      >
        <h3 className="font-semibold">Analyze a job description (ATS match)</h3>
        <input
          className={inputClass}
          placeholder="Job title"
          value={analysisForm.job_title}
          onChange={(e) =>
            setAnalysisForm({ ...analysisForm, job_title: e.target.value })
          }
          required
        />
        <textarea
          className={inputClass}
          rows={5}
          placeholder="Paste the job description"
          value={analysisForm.job_description}
          onChange={(e) =>
            setAnalysisForm({
              ...analysisForm,
              job_description: e.target.value,
            })
          }
          required
        />
        <select
          className={inputClass}
          value={analysisForm.resume_id}
          onChange={(e) =>
            setAnalysisForm({ ...analysisForm, resume_id: e.target.value })
          }
        >
          <option value="">Latest resume</option>
          {resumes.map((resume) => (
            <option key={resume.id} value={resume.id}>
              {resume.original_filename}
            </option>
          ))}
        </select>
        <button className={buttonClass} type="submit" self-start>
          Analyze with AI
        </button>
      </form>

      {analysis && (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4">
          <h3 className="font-semibold mb-2">Analysis result</h3>
          <p className="text-2xl font-bold">ATS score: {analysis.ats_score}/100</p>
          <pre className="mt-3 text-xs bg-gray-100 dark:bg-gray-900 p-3 rounded overflow-x-auto">
            {JSON.stringify(analysis.result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
