"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Backgrounds } from "@/components/backgrounds";
import { CampaignForm } from "@/components/campaign-form";
import { ErrorNote, useMe } from "@/components/shell";
import { api } from "@/lib/api";

const FORMATS: Record<string, string> = { status: "WhatsApp Status", square: "Square post", landscape: "Landscape" };
const CHANNELS = [["whatsapp_status", "WhatsApp Status"], ["whatsapp_group", "Group"], ["whatsapp_direct", "Individual"], ["other", "Other"]];

export default function CampaignPage() {
  const { id } = useParams<{ id: string }>();
  const me = useMe();
  const [c, setC] = useState<any>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [editing, setEditing] = useState(false);
  const [note, setNote] = useState("");
  useEffect(() => { api(`/campaigns/${id}`).then(setC).catch(e => setError(e.message)); }, [id]);

  if (!c) return <ErrorNote message={error} />;
  const approved = c.status === "approved" && !c.stale;
  const post = async (label: string, path: string, body?: unknown) => {
    setBusy(label); setError("");
    try { setC(await api(`/campaigns/${id}${path}`, { method: "POST", body })); }
    catch (e: any) { setError(e.message); }
    finally { setBusy(""); }
  };
  const message = [c.headline, c.body, "", ...c.offers.map((o: any) =>
    `• ${o.product_name} ${o.pack_size}: ₹${o.selling_price.replace(".00", "")} (MRP ₹${o.mrp.replace(".00", "")})`), "", c.terms].join("\n");

  async function shareImage(assetId: number) {
    setError(""); setNote("");
    try {
      const blob = await (await fetch(`/api/campaigns/${id}/assets/${assetId}?download=true`)).blob();
      const file = new File([blob], "offer.png", { type: "image/png" });
      if (navigator.canShare?.({ files: [file] })) await navigator.share({ files: [file], text: message });
      else setNote("This browser cannot share images. Download the poster and attach it in WhatsApp.");
    } catch (e: any) {
      if (e.name !== "AbortError") setError(e.message);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-bold">{c.name} <span className="rounded bg-slate-200 px-2 text-sm">{c.status}</span></h1>
        <button className="btn-plain" onClick={() => setEditing(!editing)}>{editing ? "Cancel edit" : "Edit"}</button>
      </div>
      {c.stale && <ErrorNote message="An offer in this campaign has expired or changed. Edit the products before sharing." />}
      {editing && <CampaignForm campaign={c} done={next => { setC(next); setEditing(false); }} />}
      <Backgrounds theme={c.style} />
      <div className="flex flex-wrap gap-2">
        <button className="btn" disabled={!!busy || c.stale} onClick={() => post("generate", "/generate-creative")}>
          {busy === "generate" ? "Drawing posters…" : c.assets.length ? "Redraw posters" : "Generate posters"}</button>
        {me.role === "owner" && c.status === "draft" && c.assets.length > 0 &&
          <button className="btn" disabled={!!busy || c.stale} onClick={() => post("approve", "/approve")}>Approve campaign</button>}
      </div>
      <ErrorNote message={error} />
      {note && <p role="status" className="rounded-md bg-amber-50 p-3">{note}</p>}
      {c.assets.length > 0 && !approved && <p>Check every name, price and date. Downloading unlocks after the owner approves.</p>}
      <div className="grid gap-4 sm:grid-cols-3">
        {c.assets.map((a: any) => (
          <figure key={a.id} className="card space-y-2">
            <img src={`/api/campaigns/${id}/assets/${a.id}`} alt={`${FORMATS[a.format]} poster preview`} className="w-full border" />
            <figcaption className="font-medium">{FORMATS[a.format]}</figcaption>
            {approved && <div className="flex gap-2">
              <a className="btn-plain text-sm" href={`/api/campaigns/${id}/assets/${a.id}?download=true`}>Download</a>
              <button className="btn-plain text-sm" onClick={() => shareImage(a.id)}>Share</button>
            </div>}
          </figure>
        ))}
      </div>
      {approved && (
        <section className="card space-y-2">
          <h2 className="font-bold">Message</h2>
          <textarea readOnly rows={8} value={message} aria-label="Campaign message" />
          <div className="flex flex-wrap gap-2">
            <button className="btn-plain" onClick={() => navigator.clipboard.writeText(message).then(() => setNote("Message copied."), () => setNote("Select the text and copy it."))}>Copy text</button>
            <a className="btn-plain" target="_blank" rel="noreferrer" href={`https://wa.me/?text=${encodeURIComponent(message)}`}>Open WhatsApp with text</a>
          </div>
          <h2 className="pt-2 font-bold">After you post, record where</h2>
          <div className="flex flex-wrap gap-2">
            {CHANNELS.map(([value, label]) => <button key={value} className="btn-plain text-sm" onClick={() => post("share", "/shares", { channel: value })}>+ {label}</button>)}
          </div>
          <ul className="text-sm">{c.shares.map((s: any, i: number) => <li key={i}>{s.at.slice(0, 16).replace("T", " ")} · {CHANNELS.find(x => x[0] === s.channel)?.[1]}</li>)}</ul>
        </section>
      )}
    </div>
  );
}
