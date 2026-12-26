"use client";

import { useEffect, useState } from "react";
import { ErrorNote } from "@/components/shell";
import { api } from "@/lib/api";

const EMPTY = { name: "", objective: "weekly_savings", language: "en", style: "clean", offer_ids: [] as number[], headline: "", body: "", terms: "" };

export function CampaignForm({ campaign, done }: { campaign?: any; done: (c: any) => void }) {
  const [form, setForm] = useState(() => campaign
    ? Object.fromEntries(Object.keys(EMPTY).map(k => [k, campaign[k]])) as typeof EMPTY : EMPTY);
  const [offers, setOffers] = useState<any[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { api("/offers").then(setOffers).catch(e => setError(e.message)); }, []);

  const field = (name: keyof typeof EMPTY) => ({ value: form[name] as string, onChange: (e: any) => setForm({ ...form, [name]: e.target.value }) });
  // Changing language or objective brings back that language's standard wording.
  const reword = (name: "language" | "objective") => ({ value: form[name], onChange: (e: any) => setForm({ ...form, [name]: e.target.value, headline: "", body: "", terms: "" }) });
  const toggle = (id: number) => setForm({ ...form, offer_ids: form.offer_ids.includes(id) ? form.offer_ids.filter(x => x !== id) : [...form.offer_ids, id] });
  const available = new Set((offers ?? []).map(o => o.id));
  const chosen = form.offer_ids.filter(id => !offers || available.has(id));

  return (
    <form method="post" className="card grid gap-3 sm:grid-cols-2" onSubmit={async e => {
      e.preventDefault(); setBusy(true); setError("");
      try {
        done(await api(campaign ? `/campaigns/${campaign.id}` : "/campaigns", { method: campaign ? "PUT" : "POST", body: { ...form, offer_ids: chosen } }));
      } catch (err: any) { setError(err.message); } finally { setBusy(false); }
    }}>
      <label className="sm:col-span-2">Campaign name (only you see this)<input required {...field("name")} /></label>
      <label>Objective<select {...reword("objective")}><option value="weekly_savings">Weekly savings</option><option value="monthly_savings">Monthly savings</option><option value="festival">Festival</option><option value="category">Category offers</option></select></label>
      <label>Language<select {...reword("language")}><option value="en">English</option><option value="te">Telugu</option><option value="hi">Hindi</option></select></label>
      <label>Theme<select {...field("style")}><option value="clean">Everyday</option><option value="sankranti">Sankranti</option><option value="ramadan">Ramadan</option><option value="diwali">Diwali</option><option value="festive">Other festival</option><option value="fresh">Fresh groceries</option></select></label>
      <fieldset className="sm:col-span-2">
        <legend className="text-sm font-medium">Products (up to 6; square posters take 4, landscape 3)</legend>
        {offers?.length === 0 && <p>No approved offers yet. Approve a price on the Products page first.</p>}
        {offers?.map(o => (
          <label key={o.id} className="flex items-center gap-2 py-1">
            <input type="checkbox" checked={chosen.includes(o.id)} disabled={!chosen.includes(o.id) && chosen.length >= 6} onChange={() => toggle(o.id)} />
            {o.product_name} {o.pack_size} · ₹{o.selling_price} (MRP ₹{o.mrp}) · until {o.valid_until}
          </label>
        ))}
      </fieldset>
      <label className="sm:col-span-2">Headline (blank = standard wording)<input maxLength={60} {...field("headline")} /></label>
      <label className="sm:col-span-2">Supporting text<textarea maxLength={140} {...field("body")} /></label>
      <label className="sm:col-span-2">Terms<input maxLength={160} {...field("terms")} /></label>
      <div className="sm:col-span-2"><ErrorNote message={error} />
        <button className="btn" disabled={busy || chosen.length === 0}>{campaign ? "Save changes" : "Create campaign"}</button></div>
    </form>
  );
}
