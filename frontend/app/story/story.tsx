/** Everything below the store. */
import Image from "next/image";
import { Check, MessageCircle, Mic, PhoneCall, Play } from "lucide-react";
import type { CSSProperties } from "react";
import { phone, whatsapp } from "../contact";
import { Mark } from "../nav";
import { Confetti } from "./confetti";
import { Posters } from "./posters";
import s from "./story.module.css";
import ordering from "./ordering.webp";
import owner from "./owner.webp";

/** Its turn among neighbours that rise together. */
const turn = (i: number) => ({ "--i": i }) as CSSProperties;

/** What a chat app on its own does not do for a store. Each is something the product does today. */
const MORE = [
  ["23", "languages", "Customers write in their own. Replies are spoken aloud in 11, including Hindi, Telugu and Tamil."],
  ["Your", "prices only", "Every item and price comes from your product list. The AI cannot make one up."],
  ["1 tap", "to order again", "It remembers your regulars and refills their last order at today’s prices."],
  ["Zero", "costs shared", "Your costs, margins, sales and stock are never sent to any AI."],
] as const;

/** A striped shop awning with a scalloped edge, stretched to the width of the words. */
const Awning = () => (
  <svg viewBox="0 0 90 20" preserveAspectRatio="none" aria-hidden="true">
    {Array.from({ length: 9 }, (_, i) => <path key={i} d={`M${i * 10} 0h10v13a5 7 0 0 1-10 0z`} fill={i % 2 ? "#fff" : "#a9552f"} />)}
  </svg>
);

const STAGES = ["New", "Accepted", "Ready for pickup", "Collected and paid"];

const STEPS = [
  ["Pick the offer", "Choose the item and set your price. The discount is worked out for you."],
  ["Choose the occasion", "Fresh, festive, Sankranti, Ramadan or Diwali, in English, Hindi or Telugu."],
  ["Share it", "Check it, download it and send it to your customers on WhatsApp."],
];

const QUESTIONS = [
  ["Do I need to change my billing software?", "No. Keep using what you have. You only bring your product list, as a CSV or Excel file."],
  ["Do I need a designer for the posters?", "No. You choose the offer and the occasion, and the poster is made for you. You check it before sharing."],
  ["Which languages can I use?", "Customers order in their own language. Posters are made in English, Hindi and Telugu."],
  ["Who approves prices and posters?", "You do. No price goes on a poster until you approve it, and you check each poster before sharing."],
  ["Is my store data safe?", "Your costs, margins, sales and stock are never sent to any AI or messaging service. Typed messages have personal details and prices filtered out first; voice notes are sent as spoken so they can be understood."],
];

export function Story() {
  return (
    <>
      {/* what Sang does, in three beats; each key phrase takes the shape of the thing it means */}
      <section id="about" className={s.say}>
        <p className={s.beat} data-rise="">
          Sang helps you <span className={s.tag}>market and sell</span> your products.
        </p>
        <p className={s.beat} data-rise="">
          Your customers simply order by <span className={s.bubble}>chat</span> or{" "}
          <span className={s.voice}>
            <span className={s.bars} aria-hidden="true">{[45, 80, 100, 60, 90, 50].map((h, i) => <i key={i} style={{ height: `${h}%`, ...turn(i) }} />)}</span>
            voice
          </span>, in their own language.
        </p>
        <p className={s.beat} data-rise="">
          You just <span className={s.parcel}>accept and pack</span> the order.
        </p>
      </section>

      <section id="how" className={s.part} aria-labelledby="how-title">
        <header data-rise="">
          <h2 id="how-title">It takes the <span className={s.cart} data-mark=""><i aria-hidden="true" />whole order</span></h2>
          <p>Sang answers your customer, finds the product on your shelf, quotes your price and hands you an order ready to pack.</p>
        </header>

        <div className={s.demoRow}>
          <figure className={s.side} data-rise="">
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
              <p className={`${s.got} ${s.note}`}><Play aria-hidden="true" />Reply read aloud in Hindi</p>
            </div>
          </figure>

          <figure className={s.side} data-rise="" style={turn(1)}>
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
          {MORE.map(([big, label, text], i) => (
            <li key={label} data-rise="" style={turn(i)}>
              <h3><b>{big}</b> {label}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ul>
      </section>

      <section id="offers" className={`${s.part} ${s.marketing}`} aria-labelledby="offers-title">
        <header data-rise="">
          <h2 id="offers-title">
            Your{" "}
            <span className={s.horn} data-mark="">
              <i aria-hidden="true" />
              marketing
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9 8 2M9 14l12-7M11 21h11" /></svg>
            </span>{" "}
            made easy
          </h2>
          <p>No designer and no design app. Posters for your own store and your own offers, ready to send.</p>
        </header>

        <ol className={s.steps}>
          {STEPS.map(([title, text], i) => (
            <li key={title} data-rise="" style={turn(i)}>
              <span aria-hidden="true">0{i + 1}</span>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>

        <div className={s.wall} data-rise="">
          <Confetti />
          <Posters />
        </div>
      </section>

      <section id="questions" className={`${s.part} ${s.faq}`} aria-labelledby="questions-title">
        <header data-rise="">
          <h2 id="questions-title">Questions <mark data-mark="">shop owners</mark> ask</h2>
          <p>Something else? <a href={whatsapp} target="_blank" rel="noreferrer">Ask us on WhatsApp</a></p>
        </header>
        <div className={s.answers} data-rise="">
          {QUESTIONS.map(([question, answer]) => (
            <details key={question} name="faq">
              <summary>{question}</summary>
              <p>{answer}</p>
            </details>
          ))}
        </div>
      </section>

      <footer className={s.end}>
        <div id="demo" className={s.demo} data-rise="">
          <h2>
            See it working for{" "}
            <span className={s.shop} data-mark="">
              <Awning />
              your store
            </span>
          </h2>
          <p>A short call is all it takes. Tell us what you sell and we will show you.</p>
          <div className={s.actions}>
            <a className={s.call} href={`tel:${phone}`}><PhoneCall aria-hidden="true" />Book a demo call</a>
            <a className={s.call} href={whatsapp} target="_blank" rel="noreferrer"><MessageCircle aria-hidden="true" />Chat on WhatsApp</a>
          </div>
        </div>
        <div className={s.foot}>
          <a className={s.brand} href="#top"><Mark /><span><span lang="hi">संग</span> AI</span></a>
          <nav aria-label="Footer">
            <a href="#about">How it works</a>
            <a href="#how">Online shopping</a>
            <a href="#offers">Marketing</a>
            <a href="#questions">Questions</a>
          </nav>
          <a href={`tel:${phone}`}>{phone}</a>
        </div>
      </footer>
    </>
  );
}
