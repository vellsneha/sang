/** Everything below the store. */
import Image from "next/image";
import { Check, MessageCircle, Mic, PhoneCall } from "lucide-react";
import { Mark } from "../nav";
import { Posters } from "./posters";
import s from "./story.module.css";
import ordering from "./ordering.webp";
import owner from "./owner.webp";
import oldman from "./oldman.webp";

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

export function Story() {
  return (
    <>
      <section id="how" className={s.part} aria-labelledby="how-title">
        <h2 id="how-title">How an order reaches you</h2>
        <p className={s.intro}>Your customer orders the way they talk. You get a written list.</p>
        <ol className={s.journey}>
          <li>
            <div className={s.screen}>
              <p className={s.sent}>2 kilo chawal aur ek litre doodh bhej do</p>
              <p className={`${s.sent} ${s.spoken}`}><Mic aria-hidden="true" />Voice note, 0:04</p>
            </div>
            <div className={s.who}>
              <span className={s.face}><Image src={ordering} alt="" sizes="7rem" /></span>
              <span>Your customer</span>
            </div>
            <h3>They send it by chat</h3>
            <p>Typed or spoken, in their own language.</p>
          </li>
          <li>
            <div className={s.screen}>
              <dl>
                <div><dt>chawal</dt><dd>Rice, 2 kg</dd></div>
                <div><dt>doodh</dt><dd>Milk, 1 L</dd></div>
              </dl>
            </div>
            <div className={s.who}>
              <span className={`${s.face} ${s.whole}`}><Mark /></span>
              <span>Sang AI</span>
            </div>
            <h3>It becomes a clear list</h3>
            <p>Everyday words are matched to the products you sell.</p>
          </li>
          <li>
            <div className={s.screen}>
              <div className={s.ticket}>
                <b>New order</b>
                <span>Rice<em>2 kg</em></span>
                <span>Milk<em>1 L</em></span>
                <strong><Check aria-hidden="true" />Accepted</strong>
              </div>
            </div>
            <div className={s.who}>
              <span className={s.face}><Image src={owner} alt="" sizes="7rem" /></span>
              <span>You</span>
            </div>
            <h3>You accept and pack</h3>
            <p>The reply goes back in the customer’s language.</p>
          </li>
        </ol>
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
