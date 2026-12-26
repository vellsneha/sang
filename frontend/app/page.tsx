"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ErrorNote, useMe } from "@/components/shell";
import { api } from "@/lib/api";

export default function Overview() {
  const me = useMe();
  const [data, setData] = useState<{ offers: any[]; campaigns: any[]; changes: any[] } | null>(null);
  const [error, setError] = useState("");
  const load = useCallback(async () => {
    try {
      const [offers, campaigns, changes] = await Promise.all([
        api("/offers"), api("/campaigns"), me.role === "owner" ? api("/price-changes") : Promise.resolve([]),
      ]);
      setData({ offers, campaigns, changes });
    } catch (e: any) { setError(e.message); }
  }, [me.role]);
  useEffect(() => { load(); }, [load]);

  if (!data) return <ErrorNote message={error} />;
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Overview</h1>
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="card"><div className="text-3xl font-bold">{data.offers.length}</div>Approved offers</div>
        <div className="card"><div className="text-3xl font-bold">{data.campaigns.filter(c => c.status === "approved").length}</div>Approved campaigns</div>
        <div className="card"><div className="text-3xl font-bold">{data.campaigns.filter(c => c.status === "draft").length}</div>Drafts</div>
      </div>
      <p>Start in <Link className="underline" href="/products">Products</Link>: set your price on the items you want to promote,
        then build a poster in <Link className="underline" href="/studio">Marketing Studio</Link>.</p>
      {data.changes.length > 0 && (
        <section className="card">
          <h2 className="font-bold">Enter these prices into the billing software</h2>
          <p className="text-sm text-slate-600">Approving a price here does not change your till.</p>
          <ul className="divide-y">
            {data.changes.map(c => (
              <li key={c.id} className="flex items-center justify-between gap-2 py-2">
                <span>{c.product} <span className="text-slate-500">(code {c.sku})</span>: <b>₹{c.new_price}</b></span>
                <button className="btn-plain text-sm" onClick={async () => {
                  await api(`/price-changes/${c.id}/pos-confirmed`, { method: "POST" }); load();
                }}>Done</button>
              </li>
            ))}
          </ul>
        </section>
      )}
      <ErrorNote message={error} />
    </div>
  );
}
