import { Baloo_2, Baloo_Tammudu_2, Mukta } from "next/font/google";
import Link from "next/link";
import { ChatDemo } from "./chat-demo";
import s from "./welcome.module.css";

const display = Baloo_2({ subsets: ["latin", "devanagari"], variable: "--display" });
const telugu = Baloo_Tammudu_2({ subsets: ["telugu"], variable: "--telugu", preload: false });
const body = Mukta({ subsets: ["latin", "devanagari"], weight: ["400", "600"], variable: "--body" });

export const metadata = {
  title: "Sang for grocery stores",
  description: "Stock, pickup orders and posters for your neighbourhood grocery store, with WhatsApp ordering for your customers.",
};

/** Digits only, with country code, e.g. 919876543210. Set in frontend/.env.local. */
const number = (process.env.NEXT_PUBLIC_WHATSAPP_NUMBER ?? "").replace(/\D/g, "");

function WhatsAppButton() {
  if (!number) return <span className={`${s.button} ${s.off}`}>WhatsApp number not added yet</span>;
  const text = encodeURIComponent("Hello, I would like to know about Sang for my store.");
  return <a className={s.button} href={`https://wa.me/${number}?text=${text}`}>Message us on WhatsApp</a>;
}

export default function Welcome() {
  return (
    <div className={`${s.page} ${display.variable} ${telugu.variable} ${body.variable}`}>
      <header className={s.top}>
        <span className={s.brand}>Sang</span>
        <Link href="/login">Store login</Link>
      </header>

      <main>
        <section className={s.front}>
          <div className={s.board}>
            <h1>Your kirana store, now taking orders on WhatsApp</h1>
          </div>
          <div className={s.awning} aria-hidden="true" />
          <div className={s.counter}>
            <div className={s.pitch}>
              <p>
                Sang keeps your stock in order, takes pickup orders and makes your offer posters.
                Your customers just chat, by text or voice, in their own language.
              </p>
              <WhatsAppButton />
              <p className={s.small}>Sang is an early version. Message us to hear where it stands.</p>
            </div>
            <ChatDemo />
          </div>
        </section>

        <section className={s.shelf} aria-labelledby="yours">
          <h2 id="yours">What you get behind the counter</h2>

          <article className={s.row}>
            <div className={s.tags} aria-hidden="true">
              <span>Sugar ₹46</span><span>Toor dal ₹160</span><span>Atta 5 kg ₹260</span>
            </div>
            <div>
              <h3>Stock and prices in one place</h3>
              <p>Bring in your item list and set your own prices. Customers only ever see a price you have set.</p>
            </div>
          </article>

          <article className={s.row}>
            <div className={s.slip} aria-hidden="true">
              <b>Pickup order</b>
              <span>Sugar, 2 kg</span><span>Sunflower oil, 1 L</span><span>Tea powder, 250 g</span>
              <em>Ready</em>
            </div>
            <div>
              <h3>Orders that arrive written down</h3>
              <p>Accept an order, pack it and mark it ready. No more noting items during a phone call.</p>
            </div>
          </article>

          <article className={s.row}>
            <div className={s.poster} aria-hidden="true">
              <span>Weekend offer</span><b>₹46</b><span>Sugar, 1 kg</span>
            </div>
            <div>
              <h3>Offer posters in English, Hindi and Telugu</h3>
              <p>Pick the items, choose a background and check the poster. Nothing goes out until you approve it.</p>
            </div>
          </article>
        </section>

        <section className={s.close}>
          <h2>Want it for your store?</h2>
          <p>Tell us your store’s name and what you sell.</p>
          <WhatsAppButton />
        </section>
      </main>

      <footer className={s.foot}>Sang. Prices and items shown here are examples.</footer>
    </div>
  );
}
