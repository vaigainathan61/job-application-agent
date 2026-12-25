import { useEffect, useState } from "react";
import { api } from "../api";

const inputClass =
  "px-3 py-2 rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 w-full";
const buttonClass =
  "px-3 py-2 rounded-md bg-blue-600 text-white text-sm hover:bg-blue-700 self-start";

export default function Profile() {
  const [user, setUser] = useState(null);
  const [fullName, setFullName] = useState("");
  const [profile, setProfile] = useState({
    phone: "",
    education: "",
    experience: "",
    skills: "",
    linkedin: "",
    github: "",
  });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api("/users/me"), api("/users/me/profile")])
      .then(([userData, profileData]) => {
        setUser(userData);
        setFullName(userData.full_name);
        setProfile({
          phone: profileData.phone || "",
          education: profileData.education || "",
          experience: profileData.experience || "",
          skills: (profileData.skills || []).join(", "),
          linkedin: (profileData.links || {}).linkedin || "",
          github: (profileData.links || {}).github || "",
        });
      })
      .catch((err) => setError(err.message));
  }, []);

  const save = async (event) => {
    event.preventDefault();
    setMessage("");
    setError("");
    try {
      await api("/users/me", {
        method: "PATCH",
        body: JSON.stringify({ full_name: fullName }),
      });
      await api("/users/me/profile", {
        method: "PATCH",
        body: JSON.stringify({
          phone: profile.phone,
          education: profile.education,
          experience: profile.experience,
          skills: profile.skills
            .split(",")
            .map((skill) => skill.trim())
            .filter(Boolean),
          links: { linkedin: profile.linkedin, github: profile.github },
        }),
      });
      setMessage("Profile saved");
    } catch (err) {
      setError(err.message);
    }
  };

  if (!user) return <p>{error || "Loading profile…"}</p>;

  return (
    <div className="flex flex-col gap-6 max-w-2xl">
      <h2 className="text-2xl font-bold">User Profile</h2>
      <p className="text-sm text-gray-500">
        {user.email} · This data is used to fill application forms truthfully.
      </p>
      {message && <p className="text-green-600">{message}</p>}
      {error && <p className="text-red-600">{error}</p>}
      <form onSubmit={save} className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 flex flex-col gap-3">
        <label className="flex flex-col gap-1 text-sm">
          Full name
          <input className={inputClass} value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Phone
          <input className={inputClass} value={profile.phone} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Education
          <input className={inputClass} value={profile.education} onChange={(e) => setProfile({ ...profile, education: e.target.value })} />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Experience
          <input className={inputClass} value={profile.experience} onChange={(e) => setProfile({ ...profile, experience: e.target.value })} />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Skills (comma-separated)
          <input className={inputClass} value={profile.skills} onChange={(e) => setProfile({ ...profile, skills: e.target.value })} />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          LinkedIn URL
          <input className={inputClass} value={profile.linkedin} onChange={(e) => setProfile({ ...profile, linkedin: e.target.value })} />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          GitHub URL
          <input className={inputClass} value={profile.github} onChange={(e) => setProfile({ ...profile, github: e.target.value })} />
        </label>
        <button type="submit" className={buttonClass}>
          Save profile
        </button>
      </form>
    </div>
  );
}
