/** The promise, beside the sample chat, for as long as the store is on screen. */
import s from "./hero.module.css";

export function Hero() {
  return (
    <div className={s.copy}>
      <h1>Your customers order by chat. You just <span className={s.pack}>pack</span>.</h1>
      <p>They type or speak in their own language. Sang finds the items, quotes your prices and takes the order.</p>
      <a className={s.primary} href="#demo">Book a demo call</a>
    </div>
  );
}
