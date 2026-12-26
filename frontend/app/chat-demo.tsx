"use client";

import { useState } from "react";
import s from "./landing.module.css";

const CHATS = [
  { code: "en", name: "English", lines: [
    "2 kg sugar and 1 litre sunflower oil please",
    "Added: sugar 2 kg, sunflower oil 1 L. Anything else?",
    "That’s all. Place the order",
    "Order sent to the store. We’ll tell you when it’s ready.",
  ] },
  { code: "hi", name: "हिन्दी", lines: [
    "2 किलो चीनी और 1 लीटर सनफ्लावर तेल चाहिए",
    "जोड़ दिया: चीनी 2 किलो, सनफ्लावर तेल 1 लीटर। और कुछ?",
    "बस इतना। ऑर्डर कर दीजिए",
    "ऑर्डर दुकान को भेज दिया। तैयार होते ही बताएँगे।",
  ] },
  { code: "te", name: "తెలుగు", lines: [
    "2 కిలోల చక్కెర, 1 లీటర్ సన్‌ఫ్లవర్ నూనె కావాలి",
    "చేర్చాను: చక్కెర 2 కిలోలు, సన్‌ఫ్లవర్ నూనె 1 లీటర్. ఇంకేమైనా?",
    "అంతే. ఆర్డర్ చేయండి",
    "ఆర్డర్ షాప్‌కి పంపాను. సిద్ధం కాగానే చెప్తాం.",
  ] },
];

export function ChatDemo() {
  const [code, setCode] = useState("en");
  const chat = CHATS.find(c => c.code === code)!;
  return (
    <figure className={s.phone}>
      <div className={s.languages} role="group" aria-label="Language of the sample chat">
        {CHATS.map(c => (
          <button key={c.code} type="button" lang={c.code} aria-pressed={c.code === code} onClick={() => setCode(c.code)}>
            {c.name}
          </button>
        ))}
      </div>
      <ol lang={chat.code} aria-live="polite">
        {chat.lines.map((line, i) => <li key={line} className={i % 2 ? s.store : s.customer}>{line}</li>)}
      </ol>
      <figcaption>A sample order. Try another language.</figcaption>
    </figure>
  );
}
