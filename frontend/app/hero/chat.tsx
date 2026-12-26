"use client";

/** A sample order that types itself out over the store, in one language after another. */
import { useEffect, useState } from "react";
import s from "./chat.module.css";

const CHATS = [
  { lang: "en", placeholder: "Message", lines: [
    "2 kg sugar and 1 litre sunflower oil please",
    "Added: sugar 2 kg, sunflower oil 1 L. Anything else?",
    "That’s all. Place the order",
    "Order sent to the store. We’ll tell you when it’s ready.",
  ] },
  { lang: "hi", placeholder: "संदेश", lines: [
    "2 किलो चीनी और 1 लीटर सनफ्लावर तेल चाहिए",
    "जोड़ दिया: चीनी 2 किलो, सनफ्लावर तेल 1 लीटर। और कुछ?",
    "बस इतना। ऑर्डर कर दीजिए",
    "ऑर्डर दुकान को भेज दिया। तैयार होते ही बताएँगे।",
  ] },
  { lang: "te", placeholder: "సందేశం", lines: [
    "2 కిలోల చక్కెర, 1 లీటర్ సన్‌ఫ్లవర్ నూనె కావాలి",
    "చేర్చాను: చక్కెర 2 కిలోలు, సన్‌ఫ్లవర్ నూనె 1 లీటర్. ఇంకేమైనా?",
    "అంతే. ఆర్డర్ చేయండి",
    "ఆర్డర్ షాప్‌కి పంపాను. సిద్ధం కాగానే చెప్తాం.",
  ] },
];

type Frame = { chat: number; sent: number; typed: string; waiting: boolean; hold: number };

/** Every step of the animation, in order. Even lines are the customer's and get typed. */
function script(): Frame[] {
  return CHATS.flatMap(({ lang, lines }, chat) => {
    // Split by written letter, so Hindi and Telugu vowel signs never appear on their own.
    const letters = new Intl.Segmenter(lang);
    const frames: Frame[] = [{ chat, sent: 0, typed: "", waiting: false, hold: 900 }];
    lines.forEach((line, i) => {
      if (i % 2 === 0) {
        let typed = "";
        for (const { segment } of letters.segment(line)) {
          typed += segment;
          frames.push({ chat, sent: i, typed, waiting: false, hold: segment === " " ? 90 : 55 });
        }
        frames[frames.length - 1].hold = 500;
        frames.push({ chat, sent: i + 1, typed: "", waiting: false, hold: 400 });
      } else {
        frames.push({ chat, sent: i, typed: "", waiting: true, hold: 1200 });
        frames.push({ chat, sent: i + 1, typed: "", waiting: false, hold: i === lines.length - 1 ? 3800 : 1100 });
      }
    });
    return frames;
  });
}

export function Chat() {
  const [frames, setFrames] = useState<Frame[]>([]);
  const [at, setAt] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    const all = script();
    // With reduced motion, show one finished conversation and leave it still.
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    setFrames(all);
    if (still) {
      setAt(all.findIndex(f => f.sent === CHATS[0].lines.length));
      setPaused(true);
    }
  }, []);
  useEffect(() => {
    if (paused || !frames.length) return;
    const timer = setTimeout(() => setAt(i => (i + 1) % frames.length), frames[at].hold);
    return () => clearTimeout(timer);
  }, [frames, at, paused]);

  const frame = frames[at] ?? { chat: 0, sent: 0, typed: "", waiting: false };
  const chat = CHATS[frame.chat];
  return (
    <div className={s.chat}>
      {/* Screen readers get the whole conversation once, not letter by letter. */}
      <ul className="sr-only" aria-label="A sample order by chat">
        {CHATS[0].lines.map((line, i) => <li key={line}>{i % 2 ? "Kirana Store: " : "Customer: "}{line}</li>)}
      </ul>
      <header>
        <span className={s.avatar} aria-hidden="true">K</span>
        <b>Kirana Store</b>
        <button type="button" onClick={() => setPaused(!paused)}>{paused ? "Play" : "Pause"}</button>
      </header>
      <div className={s.thread} lang={chat.lang} aria-hidden="true">
        {chat.lines.slice(0, frame.sent).map((line, i) =>
          <p key={line} className={i % 2 ? s.store : s.customer}>{line}</p>)}
        {frame.waiting && <p className={`${s.store} ${s.dots}`}><i /><i /><i /></p>}
      </div>
      <div className={s.input} lang={chat.lang} aria-hidden="true">
        <span className={frame.typed ? s.typing : s.empty}>{frame.typed || chat.placeholder}</span>
        <svg viewBox="0 0 24 24"><path d="M3 20l18-8L3 4v6l12 2-12 2z" fill="currentColor" /></svg>
      </div>
    </div>
  );
}
