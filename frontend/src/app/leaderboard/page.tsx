"use client";

import { useEffect, useState } from "react";
import { userApi, UserOut } from "@/lib/api";

export default function LeaderboardPage() {
  const [users, setUsers] = useState<UserOut[]>([]);

  useEffect(() => {
    userApi.leaderboard().then((res) => setUsers(res.data));
  }, []);

  return (
    <main className="mx-auto max-w-3xl px-6 py-10">
      <h1 className="mb-6 font-terminal text-xl text-signal-green">leaderboard</h1>
      <div className="overflow-hidden rounded-lg border border-console-border">
        <table className="w-full text-left text-sm">
          <thead className="bg-console-panelAlt text-xs uppercase tracking-wide text-console-muted">
            <tr>
              <th className="px-4 py-3">Rank</th>
              <th className="px-4 py-3">Engineer</th>
              <th className="px-4 py-3">Level</th>
              <th className="px-4 py-3">XP</th>
              <th className="px-4 py-3">Streak</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u, i) => (
              <tr key={u.id} className="border-t border-console-border bg-console-panel">
                <td className="px-4 py-3 font-terminal text-console-muted">#{i + 1}</td>
                <td className="px-4 py-3">{u.username}</td>
                <td className="px-4 py-3">{u.level}</td>
                <td className="px-4 py-3 font-terminal text-signal-green">{u.xp}</td>
                <td className="px-4 py-3">{u.current_streak}d</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </main>
  );
}
