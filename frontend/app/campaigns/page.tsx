"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ErrorNote } from "@/components/shell";
import { api } from "@/lib/api";

export default function Campaigns() {
  const [rows, setRows] = useState<any[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api("/campaigns").then(setRows).catch(e => setError(e.message)); }, []);
  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-bold">Campaigns</h1>
      <ErrorNote message={error} />
      {rows?.length === 0 && <p>No campaigns yet.</p>}
      <ul className="space-y-2">
        {rows?.map(c => (
          <li key={c.id}><Link href={`/campaigns/${c.id}`} className="card flex justify-between">
            <b>{c.name}</b><span>{c.status} · {c.created_at.slice(0, 10)}</span></Link></li>
        ))}
      </ul>
    </div>
  );
}
