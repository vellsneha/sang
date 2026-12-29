/** The promise, beside the sample chat, for as long as the store is on screen. */
import s from "./hero.module.css";

export function Hero() {
  return (
    <div className={s.copy}>
      <h1>Now your kirana store has <span className={s.key}>AI</span> too.</h1>
      <p>Put AI to work at your counter. It takes orders by chat or voice, in your customers’ own language.</p>
      <a className={s.primary} href="#demo">Book a demo call</a>
    </div>
  );
}
