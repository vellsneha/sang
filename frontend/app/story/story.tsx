/** Everything below the store: it slides up over the hero as the page scrolls. */
import { DM_Sans, Mukta, Tiro_Devanagari_Hindi } from "next/font/google";
import chat from "../hero/chat.module.css";
import s from "./story.module.css";

const display = Tiro_Devanagari_Hindi({ subsets: ["latin", "devanagari"], weight: "400", style: ["normal", "italic"], variable: "--display" });
const body = Mukta({ subsets: ["latin", "devanagari"], weight: ["300", "400", "500"], variable: "--body" });

const chatFont = DM_Sans({ subsets: ["latin"] });

/** Digits with country code, e.g. +919876543210. Set in frontend/.env.local. */
const phone = (process.env.NEXT_PUBLIC_DEMO_PHONE ?? "").replace(/[^\d+]/g, "");

/** The model names are the ones the backend calls; keep them in step. */
const MAKERS = [
  {
    name: "Sarvam", logo: "/brands/sarvam.svg", tile: "#111",
    models: [
      ["sarvam-105b-conversations", "Reads the order, including Indian words typed in English letters."],
      ["saaras:v4", "Hears voice notes, even when two languages are mixed."],
      ["mayura:v1, sarvam-translate:v1", "Translates replies into the customer’s language."],
      ["bulbul:v3", "Reads the reply aloud."],
    ],
  },
  {
    name: "Google Gemini", logo: "/brands/gemini.svg", tile: "#fff",
    models: [
      ["gemini-3.1-flash-image", "Paints rich poster backgrounds. Your names and prices are added separately, so they stay exact."],
    ],
  },
];

const PhoneIcon = () => (
  <svg viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" aria-hidden="true">
    <path d="M9 5l5 1 2 6-3 2c1.5 3 4 5.5 7 7l2-3 6 2 1 5c-1 2-3 2.5-5 2C13 25 7 17 7 9c0-2 .5-3 2-4z" />
  </svg>
);

const POSTERS = [
  { lang: "en", offer: "This weekend", item: "Sugar, 1 kg" },
  { lang: "hi", offer: "इस वीकेंड", item: "चीनी, 1 किलो" },
  { lang: "te", offer: "ఈ వారాంతం", item: "చక్కెర, 1 కిలో" },
];

/** How an order looks in the chat, drawn with the same styles as the one in the hero. */
function ChatExample() {
  return (
    <figure className={`${chat.chat} ${s.mock} ${chatFont.className}`} aria-label="A sample order in the chat">
      <header>
        <span className={chat.avatar} aria-hidden="true">K</span>
        <b>Kirana Store</b>
      </header>
      <div className={chat.thread}>
        <div className={`${chat.customer} ${chat.voice}`}>
          <div>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z" fill="currentColor" /></svg>
            <span className={chat.wave} aria-hidden="true">
              {[6, 11, 17, 9, 19, 13, 7, 16, 20, 10, 14, 8, 18, 12, 6, 15, 9, 5].map((h, i) => <i key={i} style={{ height: h }} />)}
            </span>
            <small>0:04</small>
          </div>
          <p lang="hi-Latn">“Bhaiya, 2 kilo chawal aur ek litre doodh bhej do”</p>
        </div>
        <div className={chat.cart}>
          <div className={chat.title}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12l3 4v13a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V7l3-4ZM3 7h18M16 11a4 4 0 0 1-8 0" /></svg>
            <b>Your cart</b>
            <small>2 products</small>
          </div>
          <ul>
            <li><span aria-hidden="true">🍚</span>Rice<b>2 kg</b></li>
            <li><span aria-hidden="true">🥛</span>Milk<b>1 L</b></li>
          </ul>
        </div>
        <p className={chat.customer}>Confirm order</p>
        <p className={chat.store}>Order confirmed! ✅</p>
      </div>
    </figure>
  );
}

export function Story() {
  return (
    <div className={`${s.story} ${display.variable} ${body.variable}`}>
      <section className={s.part} aria-labelledby="helps">
        <div className={s.head}>
          <h2 id="helps">How AI helps your store</h2>
          <p>It does the listening, writing and designing, so you can look after the counter.</p>
        </div>

        <div className={s.example}>
          <div className={s.points}>
            <div>
              <h3>It understands everyday talk</h3>
              <p>Typed or spoken, in the words your customers already use.</p>
            </div>
            <div>
              <h3>It writes the order for you</h3>
              <p>A clear list arrives, ready to accept and pack.</p>
            </div>
            <div>
              <h3>It replies in their language</h3>
              <p>Customers read or hear the answer the way they asked.</p>
            </div>
          </div>
          <ChatExample />
        </div>
      </section>

      <section className={s.part} aria-labelledby="services">
        <div className={s.head}>
          <h2 id="services">What you get</h2>
        </div>
        <dl className={s.rows}>
          <div>
            <dt>Ordering by chat</dt>
            <dd>Your customers order for pickup by text or voice, at any hour.</dd>
          </div>
          <div>
            <dt>Orders and stock in one place</dt>
            <dd>See what has come in, what is ready and what you sell, on one screen.</dd>
          </div>
        </dl>
      </section>

      <section className={s.marketing} aria-labelledby="marketing">
        <div className={s.head}>
          <h2 id="marketing">Marketing, with posters made for your store</h2>
          <p>Pick your offers and receive a poster in English, Hindi or Telugu. Nothing goes out until you have seen it.</p>
        </div>
        <div className={s.posters} aria-hidden="true">
          {POSTERS.map(p => (
            <div key={p.lang} lang={p.lang} className={s.poster}>
              <span>{p.offer}</span>
              <b>₹46</b>
              <span>{p.item}</span>
            </div>
          ))}
        </div>
      </section>

      <section className={s.part} aria-labelledby="ai">
        <div className={s.head}>
          <h2 id="ai">The AI behind it</h2>
          <p>Sarvam for language, because it is built for India. Google Gemini for pictures.</p>
        </div>
        <div className={s.makers}>
          {MAKERS.map(maker => (
            <div key={maker.name}>
              <h3>
                <span className={s.logo} style={{ background: maker.tile }}>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={maker.logo} alt="" />
                </span>
                {maker.name}
              </h3>
              <dl>
                {maker.models.map(([model, why]) => (
                  <div key={model}>
                    <dt>{model}</dt>
                    <dd>{why}</dd>
                  </div>
                ))}
              </dl>
            </div>
          ))}
        </div>
      </section>

      <section className={s.demo} aria-labelledby="demo">
        <h2 id="demo">See it working for your store</h2>
        <p>A short call is all it takes. Tell us what you sell and we will show you.</p>
        {phone ? <a className={s.call} href={`tel:${phone}`}><PhoneIcon />Book a demo call</a> : (
          <>
            <button type="button" className={s.call} disabled><PhoneIcon />Book a demo call</button>
            <small>Add your phone number to switch this button on.</small>
          </>
        )}
      </section>
    </div>
  );
}
