"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { authApi } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === "register") {
        await authApi.register({ email, username, password });
      }
      const res = await authApi.login({ email, password });
      localStorage.setItem("access_token", res.data.access_token);
      localStorage.setItem("refresh_token", res.data.refresh_token);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center px-6">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-sm rounded-lg border border-console-border bg-console-panel p-8 shadow-panel"
      >
        <h1 className="font-terminal text-lg text-signal-green">
          {mode === "login" ? "sign in" : "create account"}
        </h1>
        <p className="mb-6 mt-1 text-sm text-console-muted">
          {mode === "login" ? "Welcome back to the queue." : "Set up your engineer profile."}
        </p>

        {mode === "register" && (
          <div className="mb-4">
            <label className="mb-1 block text-xs text-console-muted">Username</label>
            <input
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full rounded-md border border-console-border bg-console-panelAlt px-3 py-2 text-sm outline-none focus:border-signal-green"
              placeholder="jdoe"
            />
          </div>
        )}

        <div className="mb-4">
          <label className="mb-1 block text-xs text-console-muted">Email</label>
          <input
            required
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded-md border border-console-border bg-console-panelAlt px-3 py-2 text-sm outline-none focus:border-signal-green"
            placeholder="you@company.com"
          />
        </div>

        <div className="mb-6">
          <label className="mb-1 block text-xs text-console-muted">Password</label>
          <input
            required
            type="password"
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-md border border-console-border bg-console-panelAlt px-3 py-2 text-sm outline-none focus:border-signal-green"
            placeholder="••••••••"
          />
        </div>

        {error && <p className="mb-4 text-sm text-signal-red">{error}</p>}

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-md bg-signal-green py-2.5 font-medium text-console-bg transition hover:opacity-90 disabled:opacity-50"
        >
          {loading ? "Working..." : mode === "login" ? "Sign in" : "Create account"}
        </button>

        <button
          type="button"
          onClick={() => setMode(mode === "login" ? "register" : "login")}
          className="mt-4 w-full text-center text-xs text-console-muted hover:text-signal-green"
        >
          {mode === "login" ? "Need an account? Register" : "Already have an account? Sign in"}
        </button>
      </form>
    </main>
  );
}
