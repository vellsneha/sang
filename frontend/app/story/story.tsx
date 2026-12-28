/** Everything below the store: it slides up over the hero as the page scrolls. */
import { DM_Sans, Mukta, Tiro_Devanagari_Hindi } from "next/font/google";
import Image from "next/image";
import { BadgeCheck, FileSpreadsheet, Palette, Send } from "lucide-react";
import chat from "../hero/chat.module.css";
import { Posters } from "./posters";
import { Stack } from "./stack";
import s from "./story.module.css";
import asking from "./asking.webp";
import oldman from "./oldman.webp";
// stand-in until there is a picture of her saying namaste: replace this file with it
import greeter from "./greeter.webp";

const display = Tiro_Devanagari_Hindi({ subsets: ["latin", "devanagari"], weight: "400", style: ["normal", "italic"], variable: "--display" });
const body = Mukta({ subsets: ["latin", "devanagari"], weight: ["300", "400", "500"], variable: "--body" });

const chatFont = DM_Sans({ subsets: ["latin"] });

/** The demo number, digits with country code. NEXT_PUBLIC_DEMO_PHONE in frontend/.env.local overrides it. */
const phone = (process.env.NEXT_PUBLIC_DEMO_PHONE || "+918143939688").replace(/[^\d+]/g, "");
const whatsapp = `https://wa.me/${phone.replace("+", "")}?text=${encodeURIComponent("Hello! I would like a demo of Sang for my grocery store.")}`;

const STEPS = [
  ["Import your products", "Bring your list from a CSV or Excel file.", FileSpreadsheet],
  ["Approve your prices", "No price goes on a poster until you say so.", BadgeCheck],
  ["Create the poster", "In WhatsApp status, square or landscape size.", Palette],
  ["Share it", "Download and send it on WhatsApp.", Send],
] as const;



const QUESTIONS = [
  ["Do I need to change my billing software?", "No. Keep using what you have. You only bring your product list, as a CSV or Excel file."],
  ["Which languages can I use?", "Customers order in their own language. Posters are made in English, Hindi and Telugu."],
  ["Who approves prices and posters?", "You do. No price goes on a poster until you approve it, and you check each poster before sharing."],
  ["Is my store data safe?", "Your costs, margins, sales and stock are never sent to any AI or messaging service. Typed messages have personal details and prices filtered out first; voice notes are sent as spoken so they can be understood."],
];

const PhoneIcon = () => (
  <svg viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" aria-hidden="true">
    <path d="M9 5l5 1 2 6-3 2c1.5 3 4 5.5 7 7l2-3 6 2 1 5c-1 2-3 2.5-5 2C13 25 7 17 7 9c0-2 .5-3 2-4z" />
  </svg>
);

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
    <Stack className={`${s.story} ${display.variable} ${body.variable}`}>
      <section className={`${s.part} ${s.dome}`} aria-labelledby="helps">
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

      <section className={s.marketing} aria-labelledby="marketing">
        <div className={s.head}>
          <h2 id="marketing">Put your offers on every phone</h2>
          <p>Posters made for your store, in English, Hindi or Telugu. Pick your offers, check the poster, and share it.</p>
        </div>
        <div className={s.showcase} data-reveal>
          <Posters />
        </div>
        <ol className={s.steps}>
          {STEPS.map(([title, text, Icon]) => (
            <li key={title}>
              <Icon aria-hidden="true" strokeWidth={1.6} />
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className={`${s.part} ${s.faq}`} aria-labelledby="questions">
        <h2 id="questions">Questions shop owners ask</h2>
        {/* she is wondering, he is already using it */}
        <Image className={s.asking} src={asking} alt="A shop owner with a notepad, wondering" sizes="14rem" />
        <div className={s.answers}>
          {QUESTIONS.map(([question, answer]) => (
            <details key={question} name="faq">
              <summary>{question}</summary>
              <p>{answer}</p>
            </details>
          ))}
        </div>
        <Image className={s.oldman} src={oldman} alt="An older shop owner smiling, with a phone in his hands" sizes="16rem" />
      </section>

      <section className={s.demo} aria-labelledby="demo">
        {/* a shopfront: the shutter rolls up into its box and the lights are on inside */}
        <div className={s.front} data-reveal>
          <div className={s.drum} aria-hidden="true" />
          <div className={s.opening}>
            <div className={s.inside}>
              <h2 id="demo">See it working for your store</h2>
              <p>A short call is all it takes. Tell us what you sell and we will show you.</p>
              <div className={s.actions}>
                <a className={s.call} href={`tel:${phone}`}><PhoneIcon />Book a demo call</a>
                <a className={s.call} href={whatsapp} target="_blank" rel="noreferrer">Chat on WhatsApp</a>
              </div>
            </div>
            <div className={s.shutter} aria-hidden="true">
              <span lang="hi">स्वागत</span>
              <Image className={s.greeter} src={greeter} alt="" sizes="20rem" loading="eager" />
              <i />
            </div>
          </div>
        </div>
      </section>
    </Stack>
  );
}
