"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorNote, useMe } from "@/components/shell";
import { api } from "@/lib/api";

const FORMATS: [string, string][] = [["status", "Status"], ["square", "Square"], ["landscape", "Landscape"]];

export function Backgrounds({ theme }: { theme: string }) {
  const me = useMe();
  const [items, setItems] = useState<any[]>([]);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const load = useCallback(() => api(`/backgrounds?style=${theme}`).then(setItems).catch(e => setError(e.message)), [theme]);
  useEffect(() => { load(); }, [load]);

  const create = async (format: string) => {
    setBusy(format); setError("");
    try { await api("/backgrounds", { body: { style: theme, format } }); await load(); }
    catch (e: any) { setError(e.message); }
    finally { setBusy(""); }
  };

  const use = async (id: number) => {
    setError("");
    try { await api(`/backgrounds/${id}/approve?style=${theme}`, { method: "POST" }); await load(); }
    catch (e: any) { setError(e.message); }
  };

  return (
    <section className="card space-y-3">
      <h2 className="font-bold">AI background</h2>
      <p className="text-sm text-slate-600">Optional. A new image costs about $0.07. Every image is saved, and reusing one on any theme is free. Only the theme and shape are sent to Google. After choosing, redraw the posters.</p>
      <ErrorNote message={error} />
      {FORMATS.map(([format, label]) => {
        const saved = items.filter(i => i.format === format);
        return (
          <div key={format} className="space-y-2">
            <div className="flex items-center gap-3">
              <span className="font-medium">{label} · {saved.length} saved</span>
              {me.role === "owner" && <button className="btn-plain text-sm" disabled={!!busy} onClick={() => create(format)}>
                {busy === format ? "Creating…" : "Create new"}</button>}
            </div>
            {saved.length > 0 && <div className="flex gap-3 overflow-x-auto pb-2">
              {saved.map(item => (
                <div key={item.id} className="w-36 shrink-0 space-y-1">
                  <img src={`/api/backgrounds/${item.id}/image`} alt={`${label} background made for ${item.style}`}
                    className={`w-full border-4 ${item.approved ? "border-green-700" : "border-transparent"}`} />
                  <div className="text-xs capitalize text-slate-600">{item.style}</div>
                  {item.approved ? <div className="text-sm font-medium text-green-700">In use</div>
                    : me.role === "owner" && <button className="btn text-sm" onClick={() => use(item.id)}>Use this</button>}
                </div>
              ))}
            </div>}
          </div>
        );
      })}
    </section>
  );
}
