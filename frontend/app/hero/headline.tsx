"use client";

/** The one-line promise, shown over the store just before the sample chat. */
import { Rozha_One } from "next/font/google";
import { useEffect, useState } from "react";
import s from "./headline.module.css";

const font = Rozha_One({ subsets: ["latin"], weight: "400" });
const LINES = ["Your customers can now order", "just by chatting."];
const HOLD = 3800; // words arrive one by one, then there is time to read them

/** A gold rule tapering out from a small marigold. */
function Flourish() {
  return (
    <span className={s.flourish} aria-hidden="true">
      <i />
      <svg viewBox="-12 -12 24 24">
        {Array.from({ length: 8 }, (_, i) => <ellipse key={i} cx="0" cy="-6.5" rx="3" ry="4.5" transform={`rotate(${i * 45})`} />)}
        <circle r="3" />
      </svg>
      <i />
    </span>
  );
}

export function Headline({ children }: { children: React.ReactNode }) {
  const [done, setDone] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setDone(true), HOLD);
    return () => clearTimeout(timer);
  }, []);
  if (done) return children;

  let word = 0;
  return (
    <div className={s.wrap} style={{ "--hold": `${HOLD}ms` } as React.CSSProperties}>
      <div className={s.glow}>
        <Flourish />
        <p className={`${s.line} ${font.className}`}>
          {LINES.map(line => (
            <span key={line} className={s.row}>
              {line.split(" ").map(text => (
                <span key={text} className={s.word} style={{ animationDelay: `${200 + word++ * 110}ms` }}>{text} </span>
              ))}
            </span>
          ))}
        </p>
        <Flourish />
      </div>
    </div>
  );
}
