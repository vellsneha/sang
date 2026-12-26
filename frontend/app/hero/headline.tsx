"use client";

/** The promise, shown over the store just before the sample chat. */
import { Great_Vibes, Tiro_Devanagari_Hindi } from "next/font/google";
import { useEffect, useState } from "react";
import s from "./headline.module.css";

const font = Tiro_Devanagari_Hindi({ subsets: ["latin"], weight: "400" });
const script = Great_Vibes({ subsets: ["latin"], weight: "400" });
const HOLD = 5000; // time to read it before the chat takes over

export function Headline({ children }: { children: React.ReactNode }) {
  const [done, setDone] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setDone(true), HOLD);
    return () => clearTimeout(timer);
  }, []);
  if (done) return children;
  return (
    <div className={`${s.wrap} ${font.className}`} style={{ "--hold": `${HOLD}ms` } as React.CSSProperties}>
      <p className={s.line}>
        Your customers can now <mark>order</mark> just by <mark>chatting</mark>, by text or voice,
        <span className={`${s.own} ${script.className}`}>in their own language.</span>
      </p>
      <button type="button" className={s.more} onClick={() => setDone(true)}>See how it works</button>
    </div>
  );
}
