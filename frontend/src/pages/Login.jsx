import { useState } from "react";
import { api, setToken } from "../api";

export default function Login({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
  });
  const [error, setError] = useState("");

  const update = (field) => (event) =>
    setForm({ ...form, [field]: event.target.value });

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    try {
      if (mode === "register") {
        await api("/auth/register", {
          method: "POST",
          body: JSON.stringify(form),
        });
      }
      const body = new FormData();
      body.append("username", form.email);
      body.append("password", form.password);
      const data = await api("/auth/login", { method: "POST", body });
      setToken(data.access_token);
      onLogin(data.access_token);
    } catch (err) {
      setError(err.message);
    }
  };

  const inputClass =
    "w-full px-3 py-2 rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800";

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-100 dark:bg-gray-900">
      <form
        onSubmit={submit}
        className="bg-white dark:bg-gray-800 p-8 rounded-lg shadow w-full max-w-md flex flex-col gap-4"
      >
        <h1 className="text-xl font-bold text-gray-900 dark:text-gray-100">
          AI Job Application Agent
        </h1>
        <p className="text-sm text-gray-500 dark:text-gray-400">
          {mode === "login" ? "Sign in to your account" : "Create an account"}
        </p>
        {mode === "register" && (
          <input
            className={inputClass}
            placeholder="Full name"
            value={form.full_name}
            onChange={update("full_name")}
            required
          />
        )}
        <input
          className={inputClass}
          placeholder="Email"
          type="email"
          value={form.email}
          onChange={update("email")}
          required
        />
        <input
          className={inputClass}
          placeholder="Password"
          type="password"
          value={form.password}
          onChange={update("password")}
          required
        />
        {error && <p className="text-sm text-red-600">{error}</p>}
        <button
          type="submit"
          className="bg-blue-600 text-white py-2 rounded-md hover:bg-blue-700"
        >
          {mode === "login" ? "Sign in" : "Register"}
        </button>
        <button
          type="button"
          className="text-sm text-blue-600"
          onClick={() => setMode(mode === "login" ? "register" : "login")}
        >
          {mode === "login"
            ? "Need an account? Register"
            : "Already have an account? Sign in"}
        </button>
      </form>
    </div>
  );
}
