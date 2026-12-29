/** Everything below the store. */
import Image from "next/image";
import { Check, IndianRupee, Languages, Lock, MessageCircle, Mic, PhoneCall, Play, RotateCcw } from "lucide-react";
import { Mark } from "../nav";
import { Posters } from "./posters";
import s from "./story.module.css";
import ordering from "./ordering.webp";
import owner from "./owner.webp";
import oldman from "./oldman.webp";

/** The demo number, digits with country code. NEXT_PUBLIC_DEMO_PHONE in frontend/.env.local overrides it. */
const phone = (process.env.NEXT_PUBLIC_DEMO_PHONE || "+918143939688").replace(/[^\d+]/g, "");
const whatsapp = `https://wa.me/${phone.replace("+", "")}?text=${encodeURIComponent("Hello! I would like a demo of Sang for my grocery store.")}`;

/** What a chat app on its own does not do for a store. Each is something the product does today. */
const MORE = [
  [Languages, "Talks in their language", "Text in 23 languages and spoken replies in 11, including Hindi, Telugu and Tamil."],
  [IndianRupee, "Quotes only your prices", "Every item and price comes from your product list. The AI cannot make one up."],
  [RotateCcw, "Knows your regulars", "It remembers their name and language, and repeats their last order at today’s prices."],
  [Lock, "Keeps your numbers private", "Your costs, margins, sales and stock are never sent to any AI."],
] as const;

const STAGES = ["New", "Accepted", "Ready for pickup", "Collected and paid"];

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

export function Story() {
  return (
    <>
      <section id="how" className={s.part} aria-labelledby="how-title">
        <h2 id="how-title">A shop assistant that takes the whole order</h2>
        <p className={s.intro}>Sang answers your customer, finds the product on your shelf, quotes your price and hands you an order ready to pack.</p>

        <div className={s.demoRow}>
          <figure className={s.side}>
            <figcaption className={s.who}>
              <span className={s.face}><Image src={ordering} alt="" sizes="7rem" /></span>
              <span><b>Your customer</b>asks by voice, in Hindi</span>
            </figcaption>
            <div className={s.screen}>
              <p className={`${s.sent} ${s.note}`}><Mic aria-hidden="true" />“2 kilo chawal aur ek litre doodh”</p>
              <div className={s.got}>
                <p lang="hi">कौन सा चावल?</p>
                <ul>
                  <li>Sona Masoori 1kg<em>₹72</em></li>
                  <li>Basmati 1kg<em>₹140</em></li>
                </ul>
              </div>
              <p className={s.sent}>Sona Masoori</p>
              <div className={s.got} lang="hi">
                <p>कार्ट में जोड़ दिया। कुल ₹212</p>
                <p className={s.press}>ऑर्डर करें</p>
              </div>
              <p className={`${s.got} ${s.aloud}`}><Play aria-hidden="true" />Reply read aloud in Hindi</p>
            </div>
          </figure>

          <figure className={s.side}>
            <figcaption className={s.who}>
              <span className={s.face}><Image src={owner} alt="" sizes="7rem" /></span>
              <span><b>You</b>get an order, not a message to decode</span>
            </figcaption>
            <div className={s.screen}>
              <div className={s.ticket}>
                <b>New order, for pickup</b>
                <span>Sona Masoori 1kg × 2<em>₹144</em></span>
                <span>Milk 1L × 1<em>₹68</em></span>
                <span>Total<em>₹212</em></span>
                <p><strong><Check aria-hidden="true" />Accept</strong><i>Reject</i></p>
              </div>
              <ol className={s.stages} aria-label="Stages of an order">
                {STAGES.map(stage => <li key={stage}>{stage}</li>)}
              </ol>
            </div>
          </figure>
        </div>

        <ul className={s.more}>
          {MORE.map(([Icon, title, text]) => (
            <li key={title}>
              <Icon aria-hidden="true" />
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ul>
      </section>

      <section id="offers" className={`${s.part} ${s.marketing}`} aria-labelledby="offers-title">
        <h2 id="offers-title">Put your offers on every phone</h2>
        <p className={s.lead}>Posters made for your store, in English, Hindi or Telugu. Pick your offers, check the poster and share it.</p>
        <Posters />
        <ol className={s.steps}>
          {STEPS.map(([title, text]) => (
            <li key={title}>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="questions" className={`${s.part} ${s.faq}`} aria-labelledby="questions-title">
        <div>
          <h2 id="questions-title">Questions shop owners ask</h2>
          <div className={s.ask}>
            <span className={s.face}><Image src={oldman} alt="" sizes="7rem" /></span>
            <p>Something else? <a href={whatsapp} target="_blank" rel="noreferrer">Ask us on WhatsApp</a></p>
          </div>
        </div>
        <div className={s.answers}>
          {QUESTIONS.map(([question, answer]) => (
            <details key={question} name="faq">
              <summary>{question}</summary>
              <p>{answer}</p>
            </details>
          ))}
        </div>
      </section>

      <footer className={s.end}>
        <div id="demo" className={s.demo}>
          <h2>See it working for your store</h2>
          <p>A short call is all it takes. Tell us what you sell and we will show you.</p>
          <div className={s.actions}>
            <a className={s.call} href={`tel:${phone}`}><PhoneCall aria-hidden="true" />Book a demo call</a>
            <a className={s.call} href={whatsapp} target="_blank" rel="noreferrer"><MessageCircle aria-hidden="true" />Chat on WhatsApp</a>
          </div>
        </div>
        <div className={s.foot}>
          <a className={s.brand} href="#top"><Mark />Sang AI</a>
          <nav aria-label="Footer">
            <a href="#how">How it works</a>
            <a href="#offers">Posters</a>
            <a href="#questions">Questions</a>
          </nav>
          <a href={`tel:${phone}`}>{phone}</a>
        </div>
      </footer>
    </>
  );
}
