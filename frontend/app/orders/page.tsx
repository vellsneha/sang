"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorNote } from "@/components/shell";
import { api } from "@/lib/api";

const ACTIONS: Record<string, string> = { accepted: "Accept", rejected: "Reject", ready: "Ready for pickup", collected: "Collected and paid" };
const rupees = (v: string) => `₹${v.replace(/\.0+$/, "")}`;

export default function OrdersPage() {
  const [orders, setOrders] = useState<any[] | null>(null);
  const [error, setError] = useState("");
  const load = useCallback(() => api("/orders").then(setOrders).catch(e => setError(e.message)), []);
  useEffect(() => { load(); const timer = setInterval(load, 15000); return () => clearInterval(timer); }, [load]);

  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-bold">Orders</h1>
      <p className="text-sm text-slate-600">Customers are not messaged when you change a status yet.</p>
      <ErrorNote message={error} />
      {orders?.length === 0 && <p className="card">No orders yet.</p>}
      {orders?.map(o => (
        <section key={o.id} className="card space-y-2">
          <h2 className="font-bold">#{o.id} · {o.customer_name}{o.test && " (test)"} <span className="rounded bg-slate-200 px-2 text-sm">{o.status}</span></h2>
          <div className="text-sm text-slate-600">{o.created_at.slice(0, 16).replace("T", " ")}</div>
          <ul>{o.lines.map((l: any, i: number) => (
            <li key={i}>{l.added && <span className="mr-1 rounded bg-amber-200 px-2 text-sm font-bold">added later</span>}{l.name} — {l.qty} {l.unit === "kg" ? "kg" : "×"} · {l.unit_price ? rupees(l.unit_price) : "price to confirm"}</li>
          ))}</ul>
          <div className="font-medium">Total {rupees(o.total)}{!o.complete && " plus unpriced items"}</div>
          <div className="flex flex-wrap gap-2">
            {o.next.map((s: string) => <button key={s} className={s === "rejected" ? "btn-plain" : "btn"}
              onClick={async () => { try { await api(`/orders/${o.id}/status`, { body: { status: s } }); await load(); } catch (e: any) { setError(e.message); } }}>
              {ACTIONS[s]}</button>)}
          </div>
        </section>
      ))}
    </div>
  );
}
