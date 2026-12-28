/** The promise, beside the sample chat, for as long as the store is on screen. */
import { Great_Vibes } from "next/font/google";
import s from "./hero.module.css";

/* the one flowing line on the page */
const script = Great_Vibes({ subsets: ["latin"], weight: "400" });

export function Hero() {
  return (
    <div className={s.copy}>
      <h1>
        Your customers order by chat,
        <span className={`${s.own} ${script.className}`}>in their own language.</span>
      </h1>
      <p>Typed or spoken, it reaches you as a clear list. You just pack.</p>
      <a className={s.primary} href="#demo">Book a demo call</a>
    </div>
  );
}
