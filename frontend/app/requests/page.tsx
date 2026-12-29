"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorNote } from "@/components/shell";
import { api } from "@/lib/api";

export default function RequestsPage() {
  const [notes, setNotes] = useState<any[] | null>(null);
  const [error, setError] = useState("");
  const load = useCallback(() => api("/feedback").then(setNotes).catch(e => setError(e.message)), []);
  useEffect(() => { load(); const timer = setInterval(load, 15000); return () => clearInterval(timer); }, [load]);

  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-bold">Customer requests</h1>
      <ErrorNote message={error} />
      {notes?.length === 0 && <p className="card">Nothing yet.</p>}
      {notes?.map(n => (
        <section key={n.id} className={`card space-y-2 ${n.done ? "opacity-60" : ""}`}>
          <h2 className="font-bold">{n.name}{n.test && " (test)"} <span className="text-sm font-normal text-slate-600">{n.created_at.slice(0, 16).replace("T", " ")}</span></h2>
          <p className="whitespace-pre-wrap break-words">{n.message}</p>
          {n.done ? <span className="text-sm">Done</span> :
            <button className="btn" onClick={async () => { try { await api(`/feedback/${n.id}/done`, { method: "POST" }); await load(); } catch (e: any) { setError(e.message); } }}>Mark done</button>}
        </section>
      ))}
    </div>
  );
}
