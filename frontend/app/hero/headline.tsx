"use client";

/** The one-line promise, shown over the store just before the sample chat. */
import { Baloo_2 } from "next/font/google";
import { useEffect, useState } from "react";
import s from "./headline.module.css";

const font = Baloo_2({ subsets: ["latin"], weight: "700" });
const HOLD = 2800; // long enough to read the line

export function Headline({ children }: { children: React.ReactNode }) {
  const [done, setDone] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setDone(true), HOLD);
    return () => clearTimeout(timer);
  }, []);
  if (done) return children;
  return (
    <div className={s.wrap} style={{ "--hold": `${HOLD}ms` } as React.CSSProperties}>
      <p className={`${s.line} ${font.className}`}>Your customers can now order just by chatting.</p>
    </div>
  );
}
