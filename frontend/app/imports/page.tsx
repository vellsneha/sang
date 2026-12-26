"use client";

import { useEffect, useState } from "react";
import { ErrorNote } from "@/components/shell";
import { api } from "@/lib/api";

export default function Imports() {
  const [history, setHistory] = useState<any[]>([]);
  const [preview, setPreview] = useState<any>(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const load = () => api("/imports").then(setHistory).catch(e => setError(e.message));
  useEffect(() => { load(); }, []);

  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-bold">Import products</h1>
      <label className="card">Catalogue file (.csv or .xlsx)
        <input type="file" accept=".csv,.xlsx" onChange={async e => {
          const file = e.target.files?.[0];
          if (!file) return;
          const body = new FormData();
          body.append("file", file);
          setError(""); setNote(""); setPreview(null);
          try { setPreview(await api("/imports/upload", { body })); } catch (err: any) { setError(err.message); }
          e.target.value = "";
        }} />
      </label>
      <ErrorNote message={error} />
      {note && <p role="status" className="rounded-md bg-emerald-50 p-3">{note}</p>}
      {preview && (
        <section className="card space-y-2">
          <p><b>{preview.valid}</b> valid rows, <b>{preview.failed}</b> rejected, out of {preview.total}.</p>
          {preview.already_imported && <p className="text-amber-800">This exact file was imported before. Importing again will not duplicate anything.</p>}
          {preview.errors.map((x: any) => <p key={x.row} className="text-sm text-red-800">Row {x.row}: {x.error}</p>)}
          <ul className="text-sm">{preview.preview.map((r: any) => <li key={r.sku}>{r.sku} · {r.name} · MRP ₹{r.mrp}</li>)}</ul>
          <button className="btn" disabled={!preview.valid} onClick={async () => {
            try {
              const r = await api(`/imports/${preview.id}/confirm`, { method: "POST" });
              setNote(`Added ${r.created}, updated ${r.updated}, unchanged ${r.unchanged}.`);
              setPreview(null); load();
            } catch (err: any) { setError(err.message); }
          }}>Import {preview.valid} rows</button>
        </section>
      )}
      <h2 className="font-bold">History</h2>
      <ul className="card divide-y">
        {history.map(i => <li key={i.id} className="py-2 text-sm">{i.created_at.slice(0, 10)} · {i.filename} · {i.status} · {i.successful} imported, {i.failed} rejected</li>)}
        {history.length === 0 && <li className="text-sm">No uploads yet.</li>}
      </ul>
    </div>
  );
}
