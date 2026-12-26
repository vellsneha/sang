"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorNote, useMe } from "@/components/shell";
import { api } from "@/lib/api";

const day = (offset: number) => {
  const d = new Date(Date.now() + offset * 86400000);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};

export default function Products() {
  const me = useMe();
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [page, setPage] = useState(1);
  const [list, setList] = useState<any>({ items: [], total: 0 });
  const [categories, setCategories] = useState<any[]>([]);
  const [open, setOpen] = useState<any>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    const params = new URLSearchParams({ q, page: String(page) });
    if (category) params.set("category_id", category);
    api(`/products?${params}`).then(setList).catch(e => setError(e.message));
  }, [q, category, page]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { api("/categories").then(setCategories).catch(e => setError(e.message)); }, []);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Products</h1>
        <button className="btn-plain" onClick={() => setOpen({ name: "", brand: "", pack_size: "", sold_by: "piece", mrp: "" })}>Add product</button>
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        <input aria-label="Search products" placeholder="Search by name" value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
        <select aria-label="Category" value={category} onChange={e => { setCategory(e.target.value); setPage(1); }}>
          <option value="">All categories</option>
          {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </div>
      <ErrorNote message={error} />
      {open && <Editor key={open.id ?? "new"} product={open} categories={categories} owner={me.role === "owner"}
        close={() => setOpen(null)} saved={load} />}
      <p className="text-sm text-slate-600">{list.total} products, likely best sellers first.</p>
      <ul className="card divide-y p-0">
        {list.items.map((p: any) => (
          <li key={p.id}>
            <button className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-slate-50" onClick={() => setOpen(p)}>
              <span>
                <b>{p.name}</b> <span className="text-slate-500">{p.pack_size}</span>
                <span className="block text-sm text-slate-500">{p.category}{p.needs_check && ` · check: ${p.needs_check}`}</span>
              </span>
              <span className="whitespace-nowrap text-right text-sm">
                MRP ₹{p.mrp}
                <span className="block font-bold text-emerald-700">{p.current_selling_price ? `Ours ₹${p.current_selling_price}` : ""}</span>
              </span>
            </button>
          </li>
        ))}
      </ul>
      <div className="flex gap-2">
        <button className="btn-plain" disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button>
        <button className="btn-plain" disabled={page * 50 >= list.total} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </div>
  );
}

function Editor({ product, categories, owner, close, saved }: any) {
  const [p, setP] = useState(product);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [cut, setCut] = useState(true);
  const [version, setVersion] = useState(0);
  const [offer, setOffer] = useState({
    selling_price: product.current_selling_price ?? product.suggested_price ?? "",
    valid_from: day(0), valid_until: day(7), mrp_checked: false, in_stock: false,
  });
  const field = (name: string) => ({ value: p[name] ?? "", onChange: (e: any) => setP({ ...p, [name]: e.target.value }) });
  const run = async (task: () => Promise<string>) => {
    setError(""); setNote("");
    try { setNote(await task()); saved(); } catch (e: any) { setError(e.message); }
  };
  const details = () => ({ name: p.name, brand: p.brand, pack_size: p.pack_size, sold_by: p.sold_by,
    category_id: p.category_id ? Number(p.category_id) : null, mrp: p.mrp });

  return (
    <section className="card space-y-4 border-emerald-600">
      <div className="flex justify-between"><h2 className="font-bold">{p.id ? `Code ${p.sku}` : "New product"}</h2>
        <button className="underline" onClick={close}>Close</button></div>
      <form method="post" className="grid gap-2 sm:grid-cols-3" onSubmit={e => {
        e.preventDefault();
        run(async () => {
          const result = await api(p.id ? `/products/${p.id}` : "/products", { method: p.id ? "PATCH" : "POST", body: details() });
          setP(result);
          return "Saved. An already approved offer keeps its old details until you approve again.";
        });
      }}>
        <label className="sm:col-span-3">Name on posters<input required maxLength={80} {...field("name")} /></label>
        <label>Brand<input {...field("brand")} /></label>
        <label>Pack size<input placeholder="1 kg" {...field("pack_size")} /></label>
        <label>Sold by<select {...field("sold_by")}><option value="piece">Piece</option><option value="weight">Weight</option></select></label>
        <label>Category<select {...field("category_id")}><option value="">None</option>
          {categories.map((c: any) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
        <label>MRP ₹<input required inputMode="decimal" {...field("mrp")} /></label>
        <div className="self-end"><button className="btn-plain w-full">Save details</button></div>
      </form>
      {p.id && (
        <div className="space-y-2">
          <label>Product photo (PNG or JPEG)
            <input type="file" accept="image/png,image/jpeg" onChange={e => {
              const file = e.target.files?.[0];
              if (!file) return;
              const body = new FormData();
              body.append("file", file);
              run(async () => {
                await api(`/products/${p.id}/image?remove_background=${cut}`, { body });
                setP({ ...p, has_image: true });
                setVersion(version + 1);
                return "Photo saved. Check it below, then approve the price again to use it on posters.";
              });
              e.target.value = "";
            }} />
          </label>
          <label className="flex items-center gap-2"><input type="checkbox" checked={cut} onChange={e => setCut(e.target.checked)} />Remove the background</label>
          {p.has_image && <img src={`/api/products/${p.id}/image?v=${version}`} alt={`Photo of ${p.name}`} className="max-h-48 rounded border bg-slate-200" />}
        </div>
      )}
      {p.id && owner && (
        <form method="post" className="grid gap-2 border-t pt-3 sm:grid-cols-3" onSubmit={e => {
          e.preventDefault();
          run(async () => {
            await api("/offers", { body: { product_id: p.id, ...offer } });
            return "Price approved. It is now available in Marketing Studio. Enter it into your billing software too.";
          });
        }}>
          <h3 className="font-bold sm:col-span-3">Approve an offer price</h3>
          <label>Our price ₹<input required inputMode="decimal" value={offer.selling_price} onChange={e => setOffer({ ...offer, selling_price: e.target.value })} /></label>
          <label>From<input type="date" required value={offer.valid_from} onChange={e => setOffer({ ...offer, valid_from: e.target.value })} /></label>
          <label>Until<input type="date" required value={offer.valid_until} onChange={e => setOffer({ ...offer, valid_until: e.target.value })} /></label>
          <label className="flex items-center gap-2 sm:col-span-3"><input type="checkbox" checked={offer.mrp_checked} onChange={e => setOffer({ ...offer, mrp_checked: e.target.checked })} />I checked the MRP on the shelf</label>
          <label className="flex items-center gap-2 sm:col-span-3"><input type="checkbox" checked={offer.in_stock} onChange={e => setOffer({ ...offer, in_stock: e.target.checked })} />It is in stock</label>
          <div><button className="btn w-full">Approve price</button></div>
        </form>
      )}
      <ErrorNote message={error} />
      {note && <p role="status" className="rounded-md bg-emerald-50 p-3">{note}</p>}
    </section>
  );
}
