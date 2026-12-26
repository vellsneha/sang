/** Everything below the store: it slides up over the hero as the page scrolls. */
import { DM_Sans, Mukta, Tiro_Devanagari_Hindi } from "next/font/google";
import chat from "../hero/chat.module.css";
import { Counter } from "./counter";
import s from "./story.module.css";

const display = Tiro_Devanagari_Hindi({ subsets: ["latin", "devanagari"], weight: "400", style: ["normal", "italic"], variable: "--display" });
const body = Mukta({ subsets: ["latin", "devanagari"], weight: ["300", "400", "500"], variable: "--body" });

const chatFont = DM_Sans({ subsets: ["latin"] });

/** The demo number, digits with country code. NEXT_PUBLIC_DEMO_PHONE in frontend/.env.local overrides it. */
const phone = (process.env.NEXT_PUBLIC_DEMO_PHONE || "+918143939688").replace(/[^\d+]/g, "");
const whatsapp = `https://wa.me/${phone.replace("+", "")}?text=${encodeURIComponent("Hello! I would like a demo of Sang for my grocery store.")}`;

const STEPS = [
  ["Import your products", "Bring your list from a CSV or Excel file."],
  ["Approve your prices", "No price goes on a poster until you say so."],
  ["Create the poster", "In WhatsApp status, square or landscape size."],
  ["Share it", "Download and send it on WhatsApp."],
];

const QUESTIONS = [
  ["Do I need to change my billing software?", "No. Keep using what you have. You only bring your product list, as a CSV or Excel file."],
  ["Which languages can I use?", "Customers order in their own language. Posters are made in English, Hindi and Telugu."],
  ["Who approves prices and posters?", "You do. No price goes on a poster until you approve it, and you check each poster before sharing."],
  ["Is my store data safe?", "Your costs, margins, sales and stock are never sent to any AI or messaging service. Typed messages have personal details and prices filtered out first; voice notes are sent as spoken so they can be understood."],
];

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

/** The items as they appear in the chat, drawn with the same styles as the cart in the hero. */
function Cart() {
  return (
    <div className={`${chat.cart} ${s.cart} ${chatFont.className}`}>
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

        <div className={s.change}>
          <div className={s.side}>
            <p className={s.label}>What your customer says</p>
            <div>
            <div className={s.voice} aria-hidden="true">
              {[8, 16, 26, 14, 30, 20, 34, 18, 26, 12, 22, 30, 16, 9].map((h, i) => <i key={i} style={{ height: h, animationDelay: `${i * 90}ms` }} />)}
            </div>
            <blockquote lang="hi-Latn">“Bhaiya, 2 kilo chawal aur ek litre doodh bhej do.”</blockquote>
            </div>
          </div>
          <span className={s.arrow} aria-hidden="true">→</span>
          <div className={s.side}>
            <p className={s.label}>What reaches you</p>
            <Cart />
          </div>
        </div>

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
      </section>

      <section className={`${s.part} ${s.owner}`} aria-labelledby="counter">
        <div>
          <h2 id="counter">Your side of the counter</h2>
          <p className={s.lead}>Every chat order lands on your screen already written and priced. You only pack it.</p>
          <dl>
            <div>
              <dt>No calls to note down</dt>
              <dd>Orders wait in one list while you serve the person in front of you.</dd>
            </div>
            <div>
              <dt>Your own prices</dt>
              <dd>Taken from your product list, so the total is worked out for you.</dd>
            </div>
            <div>
              <dt>Nothing slips through</dt>
              <dd>Each order shows where it stands, from new to collected and paid.</dd>
            </div>
          </dl>
        </div>
        <Counter />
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
        <ol className={s.steps}>
          {STEPS.map(([title, text]) => (
            <li key={title}>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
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

      <section className={`${s.part} ${s.faq}`} aria-labelledby="questions">
        <h2 id="questions">Questions shop owners ask</h2>
        <div>
          {QUESTIONS.map(([question, answer]) => (
            <details key={question} name="faq">
              <summary>{question}</summary>
              <p>{answer}</p>
            </details>
          ))}
        </div>
      </section>

      <section className={s.demo} aria-labelledby="demo">
        <h2 id="demo">See it working for your store</h2>
        <p>A short call is all it takes. Tell us what you sell and we will show you.</p>
        <div className={s.actions}>
          <a className={s.call} href={`tel:${phone}`}><PhoneIcon />Book a demo call</a>
          <a className={s.call} href={whatsapp} target="_blank" rel="noreferrer">Chat on WhatsApp</a>
        </div>
      </section>
    </div>
  );
}
