"use client";

/** A sample order that types itself out over the store, in one language after another. */
import { DM_Sans } from "next/font/google";
import { useEffect, useState } from "react";
import s from "./chat.module.css";

const font = DM_Sans({ subsets: ["latin"] }); // Hindi and Telugu fall back to the system's fonts

const CHATS = [
  { lang: "en", name: "English", letter: "A", placeholder: "Message", order: "2 bread, 1 milk and 12 eggs please",
    cart: "Your cart", count: "3 products", items: ["Bread", "Milk", "Eggs"], note: "Sample items · No payment required",
    confirm: "Confirm my order", done: "Demo order confirmed!", preview: "This is only a preview. No order was sent to a store." },
  { lang: "hi", name: "हिन्दी", letter: "अ", placeholder: "संदेश", order: "2 ब्रेड, 1 दूध और 12 अंडे चाहिए",
    cart: "आपका कार्ट", count: "3 सामान", items: ["ब्रेड", "दूध", "अंडे"], note: "नमूना सामान · कोई भुगतान नहीं",
    confirm: "ऑर्डर पक्का कर दीजिए", done: "डेमो ऑर्डर पक्का हो गया!", preview: "यह सिर्फ़ एक झलक है। दुकान को कोई ऑर्डर नहीं भेजा गया।" },
  { lang: "te", name: "తెలుగు", letter: "అ", placeholder: "సందేశం", order: "2 బ్రెడ్, 1 పాలు, 12 గుడ్లు కావాలి",
    cart: "మీ కార్ట్", count: "3 వస్తువులు", items: ["బ్రెడ్", "పాలు", "గుడ్లు"], note: "నమూనా వస్తువులు · చెల్లింపు అవసరం లేదు",
    confirm: "నా ఆర్డర్ ఖరారు చేయండి", done: "డెమో ఆర్డర్ ఖరారైంది!", preview: "ఇది ప్రివ్యూ మాత్రమే. షాప్‌కి ఆర్డర్ పంపలేదు." },
];
const PICTURES = ["🍞", "🥛", "🥚"];
const AMOUNTS = [2, 1, 12];

/** shown: 1 the order, 2 the cart, 3 the confirmation request, 4 the reply to it. */
type Frame = { chat: number; shown: number; typed: string; waiting: boolean; hold: number };

/** Every step of the animation, in order. */
function script(): Frame[] {
  return CHATS.flatMap(({ lang, order, confirm }, chat) => {
    // Split by written letter, so Hindi and Telugu vowel signs never appear on their own.
    const letters = new Intl.Segmenter(lang);
    const frames: Frame[] = [];
    const step = (shown: number, hold: number, typed = "", waiting = false) =>
      frames.push({ chat, shown, typed, waiting, hold });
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
    type(2, confirm);
    step(3, 400);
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

  const frame = frames[at] ?? { chat: 0, shown: 0, typed: "", waiting: false };
  const chat = CHATS[frame.chat];
  const english = CHATS[0];
  return (
    <div className={`${s.chat} ${font.className}`}>
      {/* Screen readers get the whole conversation once, not letter by letter. */}
      <p className="sr-only">
        A sample order by chat. Customer: {english.order}. {english.cart}: {english.items.map((name, i) => `${name} × ${AMOUNTS[i]}`).join(", ")}.
        Customer: {english.confirm}. {english.done} {english.preview}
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
            <small>{chat.note}</small>
          </div>
        )}
        {frame.shown >= 3 && <p className={s.customer}>{chat.confirm}</p>}
        {frame.shown >= 4 && <p className={s.store}>{chat.done} ✅<small>{chat.preview}</small></p>}
        {frame.waiting && <p className={`${s.store} ${s.dots}`}><i /><i /><i /></p>}
      </div>
      <div className={s.input} lang={chat.lang} aria-hidden="true">
        <span className={frame.typed ? s.typing : s.empty}>{frame.typed || chat.placeholder}</span>
        <svg viewBox="0 0 24 24"><path d="M3 20l18-8L3 4v6l12 2-12 2z" fill="currentColor" /></svg>
      </div>
    </div>
  );
}
