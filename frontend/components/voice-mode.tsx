"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

// Hands-free talking: listen, send when the speaker pauses, read the reply aloud, listen again.
// Replies are spoken by a voice on this computer only, so no price is sent out to be read.
const PAUSE = 1300;    // silence that ends a sentence
const IDLE = 10000;    // nothing said: start a fresh recording
const LONGEST = 29000; // the speech service takes 30 seconds at most

function speakable(replies: any[]) {
  return replies.filter(r => r.type !== "audio").map(r => [r.text, ...(r.rows || []).slice(0, 5).map((x: any) => x.title)].filter(Boolean).join(". "))
    .join(". ").split("\n").filter(line => !line.includes("🎤")).join(". ")
    .replace(/₹\s?/g, "rupees ").replace(/\p{Extended_Pictographic}|[*_•]/gu, "");
}

let current: HTMLAudioElement | null = null;

function play(file: string) {
  return new Promise<void>(done => {
    current = new Audio(`/api/bot/files/${file}`);
    current.onended = current.onpause = current.onerror = () => done();
    current.play().catch(() => done());
  });
}

function speak(text: string) {
  return new Promise<void>(done => {
    // Pick a voice for the script of the reply. Without one, stay silent.
    const language = [["hi", /[\u0900-\u097f]/], ["te", /[\u0c00-\u0c7f]/], ["ta", /[\u0b80-\u0bff]/],
      ["kn", /[\u0c80-\u0cff]/], ["ml", /[\u0d00-\u0d7f]/]].find(([, s]) => (s as RegExp).test(text))?.[0] || "en";
    const local = speechSynthesis.getVoices().filter(v => v.localService && v.lang.startsWith(language as string));
    const voice = local.find(v => v.lang === "en-IN") || local[0];
    if (!voice || !text) return done(); // never fall back to an online voice
    const say = new SpeechSynthesisUtterance(text);
    say.voice = voice;
    say.onend = say.onerror = () => done();
    speechSynthesis.speak(say);
  });
}

export function VoiceMode({ onReplies, onError }: { onReplies: (r: any[]) => void; onError: (m: string) => void }) {
  const [state, setState] = useState("");
  const stop = useRef<() => void>(() => {});
  useEffect(() => () => stop.current(), []);

  async function start() {
    onError("");
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch { return onError("Allow the microphone for this page to use voice mode."); }
    const audio = new AudioContext();
    const meter = audio.createAnalyser();
    audio.createMediaStreamSource(stream).connect(meter);
    const samples = new Float32Array(meter.fftSize);
    let on = true;
    speechSynthesis.getVoices(); // the list loads on first use
    stop.current = () => {
      if (!on) return;
      on = false;
      speechSynthesis.cancel();
      current?.pause();
      stream.getTracks().forEach(t => t.stop());
      audio.close();
      setState("");
    };

    const listen = () => new Promise<Blob | null>(done => {
      const media = new MediaRecorder(stream);
      const parts: Blob[] = [];
      const began = Date.now();
      let heard = 0, last = 0;
      const timer = setInterval(() => {
        meter.getFloatTimeDomainData(samples);
        const level = Math.sqrt(samples.reduce((sum, v) => sum + v * v, 0) / samples.length);
        const now = Date.now();
        if (level > 0.03) { heard += 100; last = now; }
        const finished = heard >= 300 && now - last > PAUSE;
        if (!on || finished || now - began > (heard ? LONGEST : IDLE)) media.stop();
      }, 100);
      media.ondataavailable = e => parts.push(e.data);
      media.onstop = () => {
        clearInterval(timer);
        done(on && heard >= 300 ? new Blob(parts, { type: media.mimeType.split(";")[0] }) : null);
      };
      media.start();
    });

    while (on) {
      setState("Listening…");
      const note = await listen();
      if (!note || !on) continue;
      setState("Thinking…");
      try {
        const body = new FormData();
        body.append("file", note, "note");
        const { replies } = await api("/shop/test-voice", { body });
        if (!on) break;
        onReplies(replies);
        setState("Speaking…");
        const spoken = replies.find((r: any) => r.type === "audio");
        await (spoken ? play(spoken.file) : speak(speakable(replies)));
      } catch (e: any) { onError(e.message); stop.current(); }
    }
  }

  return (
    <div className="flex items-center gap-3">
      <button type="button" className={state ? "btn" : "btn-plain"} onClick={() => state ? stop.current() : start()}>
        {state ? "End voice mode" : "🎧 Voice mode"}
      </button>
      <span className="text-sm text-slate-600" aria-live="polite">{state}</span>
    </div>
  );
}
