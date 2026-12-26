"use client";

/** The promise, shown over the store just before the sample chat. */
import { Baloo_2 } from "next/font/google";
import { useEffect, useState } from "react";
import s from "./headline.module.css";

const font = Baloo_2({ subsets: ["latin"], weight: ["500", "700"] });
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
      <p className={s.line}>Your customers can now order just by chatting, by text or voice, in their own language.</p>
      <button type="button" className={s.more} onClick={() => setDone(true)}>See how it works</button>
    </div>
  );
}
