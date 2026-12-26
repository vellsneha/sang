"use client";

import { useEffect, useRef, useState } from "react";
import { ErrorNote, useMe } from "@/components/shell";
import { VoiceMode } from "@/components/voice-mode";
import { api } from "@/lib/api";

type Choice = { id: string; title: string; description?: string };
type Entry = { mine?: boolean; type: "audio" | "text" | "image" | "sticker" | "buttons" | "list"; text?: string; file?: string;
  buttons?: Choice[]; rows?: Choice[]; replyTo?: string };

export default function ChatPage() {
  const me = useMe();
  const [log, setLog] = useState<Entry[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [customer, setCustomer] = useState(false);
  const recorder = useRef<MediaRecorder | null>(null);
  const [recording, setRecording] = useState(false);
  const [replyTo, setReplyTo] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const [gone, setGone] = useState<string[]>([]);

  // The owner's chat is kept in this browser, so old posters can still be replied to.
  useEffect(() => {
    try { setLog(JSON.parse(localStorage.getItem("posterChat") || "[]")); } catch { /* start empty */ }
  }, []);
  useEffect(() => {
    if (!customer && log.length) localStorage.setItem("posterChat", JSON.stringify(log.slice(-100)));
  }, [log, customer]);

  async function record() {
    if (recording) return recorder.current?.stop();
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const media = new MediaRecorder(stream);
      const parts: Blob[] = [];
      const limit = setTimeout(() => media.state === "recording" && media.stop(), 29000);
      media.ondataavailable = e => parts.push(e.data);
      media.onstop = async () => {
        clearTimeout(limit);
        stream.getTracks().forEach(t => t.stop());
        setRecording(false); setBusy(true);
        setLog(l => [...l, { mine: true, type: "text", text: "🎤 Voice note" }]);
        try {
          const body = new FormData();
          body.append("file", new Blob(parts, { type: media.mimeType.split(";")[0] }), "note");
          const { replies } = await api("/shop/test-voice", { body });
          setLog(l => [...l, ...replies]);
          const spoken = replies.find((r: Entry) => r.type === "audio");
          if (spoken) new Audio(`/api/bot/files/${spoken.file}`).play().catch(() => {});
        } catch (e: any) { setError(e.message); }
        finally { setBusy(false); }
      };
      media.start();
      recorder.current = media;
      setRecording(true);
    } catch { setError("Allow the microphone for this page to record a voice note."); }
  }

  if (me.role !== "owner") return <p>Only the store owner can use the chat.</p>;

  async function send(text: string, shown = text) {
    if (!text || busy) return;
    const reply_to = customer ? "" : replyTo;
    setDraft(""); setReplyTo(""); setError(""); setBusy(true);
    setLog(l => [...l, { mine: true, type: "text", text: shown, replyTo: reply_to }]);
    try {
      const { replies } = await api(customer ? "/shop/test-message" : "/bot/message", { body: reply_to ? { text, reply_to } : { text } });
      setLog(l => [...l, ...replies]);
    } catch (e: any) { setError(e.message); }
    finally { setBusy(false); }
  }

  return (
    <div className="mx-auto max-w-md space-y-3">
      <h1 className="text-2xl font-bold">Test chat</h1>
      <div className="flex gap-2">
        {[[false, "Poster maker (you)"], [true, "Shop (customer)"]].map(([value, name]) => (
          <button key={String(value)} className={customer === value ? "btn" : "btn-plain"}
            onClick={() => {
              setCustomer(value as boolean); setError(""); setReplyTo("");
              setLog(value ? [] : JSON.parse(localStorage.getItem("posterChat") || "[]"));
            }}>{name}</button>
        ))}
      </div>
      <p className="text-sm text-slate-600">WhatsApp is not connected here. {customer
        ? "This is what a customer would see. Orders you place appear under Orders, marked as test."
        : "Replying YES approves the price for real."}</p>
      <div className="space-y-2" aria-live="polite">
        {log.length === 0 && <p className="card">Try: <b>{customer ? "hi" : "sugar 1kg 50, sankranti"}</b></p>}
        {log.map((m, i) => (
          <div key={i} className={`flex flex-col ${m.mine ? "items-end" : "items-start"}`}>
            {m.replyTo && <img src={`/api/bot/files/${m.replyTo}`} alt="Poster you replied to" className="w-16 border" />}
            {m.type === "audio" && <audio controls src={`/api/bot/files/${m.file}`} />}
            {m.type === "text" && <p className={`max-w-[85%] whitespace-pre-line rounded-lg p-3 ${m.mine ? "bg-emerald-100" : "border bg-white"}`}>{m.text}</p>}
            {(m.type === "buttons" || m.type === "list") && <div className="max-w-[85%] space-y-2 rounded-lg border bg-white p-3">
              <p className="whitespace-pre-line">{m.text}</p>
              {m.buttons?.map(b => <button key={b.id} className="btn-plain mr-2 text-sm" disabled={busy} onClick={() => send(b.id, b.title)}>{b.title}</button>)}
              {m.rows?.map(r => <button key={r.id} className="btn-plain block w-full text-left text-sm" disabled={busy} onClick={() => send(r.id, r.title)}>
                <b className="block">{r.title}</b><span className="text-slate-600">{r.description}</span></button>)}
            </div>}
            {(m.type === "image" || m.type === "sticker") && gone.includes(m.file!) &&
              <p className="text-sm text-slate-500">This poster is no longer kept.</p>}
            {(m.type === "image" || m.type === "sticker") && !gone.includes(m.file!) && <>
              <img src={`/api/bot/files/${m.file}`} alt={m.type === "image" ? "Status image" : "Sticker"}
                onError={() => setGone(g => [...g, m.file!])}
                className={m.type === "image" ? "w-56 border" : "w-40"}
                onClick={() => { if (!customer) { setReplyTo(m.file!); input.current?.focus(); } }} />
              <div className="flex gap-4 text-sm">
                <a className="underline" href={`/api/bot/files/${m.file}`} download>Download {m.type}</a>
                {!customer && <button type="button" className="underline"
                  onClick={() => { setReplyTo(m.file!); input.current?.focus(); }}>Reply</button>}
              </div>
            </>}
          </div>
        ))}
        {busy && <p className="text-sm text-slate-500">Working…</p>}
      </div>
      <ErrorNote message={error} />
      {customer && <VoiceMode onError={setError}
        onReplies={replies => setLog(l => [...l, { mine: true, type: "text", text: "🎤 Voice" }, ...replies])} />}
      {replyTo && <div className="flex items-center gap-3 rounded-lg border bg-white p-2 text-sm">
        <img src={`/api/bot/files/${replyTo}`} alt="" className="h-16 border" />
        <span className="flex-1">Replying to this poster. Say what to change.</span>
        <button type="button" className="btn-plain" onClick={() => setReplyTo("")}>Cancel</button>
      </div>}
      <form onSubmit={e => { e.preventDefault(); send(draft.trim()); }} className="flex gap-2">
        <input ref={input} className="flex-1" value={draft} onChange={e => setDraft(e.target.value)} aria-label="Message" placeholder={customer ? "Item name" : "Item and price"} maxLength={300} />
        <button className="btn" disabled={busy}>Send</button>
        {customer && <button type="button" className={recording ? "btn" : "btn-plain"} disabled={busy} onClick={record}>
          {recording ? "Stop" : "🎤 Speak"}</button>}
      </form>
    </div>
  );
}
