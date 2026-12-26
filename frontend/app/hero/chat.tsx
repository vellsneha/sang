"use client";

/** A sample order over the store: typed, then confirmed by voice, in one language after another. */
import { DM_Sans } from "next/font/google";
import { useEffect, useState } from "react";
import s from "./chat.module.css";

const font = DM_Sans({ subsets: ["latin"] }); // Hindi and Telugu fall back to the system's fonts

const CHATS = [
  { lang: "en", name: "English", letter: "A", placeholder: "Message", order: "2 bread, 1 milk and 12 eggs please",
    cart: "Your cart", count: "3 products", items: ["Bread", "Milk", "Eggs"],
    confirm: "Confirm my order", done: "Order confirmed!" },
  { lang: "hi", name: "हिन्दी", letter: "अ", placeholder: "संदेश", order: "2 ब्रेड, 1 दूध और 12 अंडे चाहिए",
    cart: "आपका कार्ट", count: "3 सामान", items: ["ब्रेड", "दूध", "अंडे"],
    confirm: "ऑर्डर पक्का कर दीजिए", done: "ऑर्डर पक्का हो गया!" },
  { lang: "te", name: "తెలుగు", letter: "అ", placeholder: "సందేశం", order: "2 బ్రెడ్, 1 పాలు, 12 గుడ్లు కావాలి",
    cart: "మీ కార్ట్", count: "3 వస్తువులు", items: ["బ్రెడ్", "పాలు", "గుడ్లు"],
    confirm: "నా ఆర్డర్ ఖరారు చేయండి", done: "ఆర్డర్ ఖరారైంది!" },
];
const PICTURES = ["🍞", "🥛", "🥚"];
const AMOUNTS = [2, 1, 12];
/** Bar heights of a spoken message, as percentages. */
const WAVE = [35, 60, 90, 55, 75, 100, 65, 40, 80, 95, 50, 70, 45, 85, 60, 30, 55, 40];
const Wave = () => <span className={s.wave}>{WAVE.map((h, i) => <i key={i} style={{ height: `${h}%`, animationDelay: `${i * -0.11}s` }} />)}</span>;

/** shown: 1 the order, 2 the cart, 3 the spoken confirmation, 4 the reply to it. recording counts up while speaking. */
type Frame = { chat: number; shown: number; typed: string; waiting: boolean; recording: number; hold: number };

/** Every step of the animation, in order. */
function script(): Frame[] {
  return CHATS.flatMap(({ lang, order }, chat) => {
    // Split by written letter, so Hindi and Telugu vowel signs never appear on their own.
    const letters = new Intl.Segmenter(lang);
    const frames: Frame[] = [];
    const step = (shown: number, hold: number, typed = "", waiting = false, recording = 0) =>
      frames.push({ chat, shown, typed, waiting, recording, hold });
    const type = (shown: number, line: string) => {
      let typed = "";
      for (const { segment } of letters.segment(line)) step(shown, 55, typed += segment);
      step(shown, 500, typed);
    };
    step(0, 900);
    type(0, order);
    step(1, 400);
    step(1, 1200, "", true);
    step(2, 2400);
    for (let tick = 1; tick <= 12; tick++) step(2, 200, "", false, tick); // speaking
    step(3, 700);
    step(3, 1200, "", true);
    step(4, 4500);
    return frames;
  });
}

export function Chat() {
  const [frames, setFrames] = useState<Frame[]>([]);
  const [at, setAt] = useState(0);
  const [picked, setPicked] = useState(false);
  const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

  useEffect(() => {
    const all = script();
    setFrames(all);
    // With reduced motion, show one finished conversation and leave it still.
    if (still()) {
      setPicked(true);
      setAt(all.findIndex(f => f.shown === 4));
    }
  }, []);
  useEffect(() => {
    if (!frames.length) return;
    // Languages take turns until the visitor picks one; that one plays once and stays.
    const next = (at + 1) % frames.length;
    if (picked && frames[next].chat !== frames[at].chat) return;
    const timer = setTimeout(() => setAt(next), frames[at].hold);
    return () => clearTimeout(timer);
  }, [frames, at, picked]);

  function pick(chat: number) {
    setPicked(true);
    setAt(frames.findIndex(f => f.chat === chat && (!still() || f.shown === 4)));
  }

  const frame = frames[at] ?? { chat: 0, shown: 0, typed: "", waiting: false, recording: 0 };
  const chat = CHATS[frame.chat];
  const english = CHATS[0];
  return (
    <div className={`${s.chat} ${font.className}`}>
      {/* Screen readers get the whole conversation once, not letter by letter. */}
      <p className="sr-only">
        A sample order by chat. Customer: {english.order}. {english.cart}: {english.items.map((name, i) => `${name} × ${AMOUNTS[i]}`).join(", ")}.
        Customer, by voice message: {english.confirm}. {english.done}
      </p>
      <header>
        <span className={s.avatar} aria-hidden="true">K</span>
        <b>Kirana Store</b>
        <div className={s.languages} role="group" aria-label="Language of the sample chat">
          {CHATS.map((c, i) => (
            <button key={c.lang} type="button" lang={c.lang} aria-pressed={i === frame.chat} aria-label={c.name} title={c.name}
              onClick={() => pick(i)}>
              {c.letter}
            </button>
          ))}
        </div>
      </header>
      <div className={s.thread} lang={chat.lang} aria-hidden="true">
        {frame.shown >= 1 && <p className={s.customer}>{chat.order}</p>}
        {frame.shown >= 2 && (
          <div className={s.cart}>
            <div className={s.title}>
              <svg viewBox="0 0 24 24"><path d="M6 3h12l3 4v13a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V7l3-4ZM3 7h18M16 11a4 4 0 0 1-8 0" /></svg>
              <b>{chat.cart}</b>
              <small>{chat.count}</small>
            </div>
            <ul>
              {chat.items.map((name, i) => (
                <li key={name}><span>{PICTURES[i]}</span>{name}<b>× {AMOUNTS[i]}</b></li>
              ))}
            </ul>
          </div>
        )}
        {frame.shown >= 3 && (
          <div className={`${s.customer} ${s.voice}`}>
            <div>
              <svg viewBox="0 0 24 24"><path d="M8 5l11 7-11 7z" fill="currentColor" /></svg>
              <Wave />
              <small>0:02</small>
            </div>
            <p>“{chat.confirm}”</p>
          </div>
        )}
        {frame.shown >= 4 && <p className={s.store}>{chat.done} ✅</p>}
        {frame.waiting && <p className={`${s.store} ${s.dots}`}><i /><i /><i /></p>}
      </div>
      <div className={s.bar} lang={chat.lang} aria-hidden="true">
        <div className={s.input}>
          {frame.recording ? (
            <div className={s.recording}>
              <b />
              <small>0:0{Math.ceil(frame.recording / 6)}</small>
              <Wave />
            </div>
          ) : (
            <span className={frame.typed ? s.typing : s.empty}>{frame.typed || chat.placeholder}</span>
          )}
        </div>
        {/* a microphone until there is something typed to send, as in messaging apps */}
        <div className={`${s.action} ${frame.recording ? s.live : ""}`}>
          {frame.typed ? (
            <svg viewBox="0 0 24 24"><path d="M3 20l18-8L3 4v6l12 2-12 2z" fill="currentColor" /></svg>
          ) : (
            <svg viewBox="0 0 24 24">
              <rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor" />
              <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
          )}
        </div>
      </div>
    </div>
  );
}
