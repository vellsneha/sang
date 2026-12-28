/** Everything below the store. */
import Image from "next/image";
import { PhoneCall } from "lucide-react";
import { Posters } from "./posters";
import s from "./story.module.css";
import notepad from "./asking.webp";
import ordering from "./ordering.webp";
import chai from "./chai.webp";
import oldman from "./oldman.webp";

/** The demo number, digits with country code. NEXT_PUBLIC_DEMO_PHONE in frontend/.env.local overrides it. */
const phone = (process.env.NEXT_PUBLIC_DEMO_PHONE || "+918143939688").replace(/[^\d+]/g, "");
const whatsapp = `https://wa.me/${phone.replace("+", "")}?text=${encodeURIComponent("Hello! I would like a demo of Sang for my grocery store.")}`;

/** One order, start to finish, as the shop owner lives it. */
const DAY = [
  [notepad, "A shop owner writing in a notepad and trying to remember", "Today you write it all down",
    "Orders come as calls and voice notes. You note them between customers, then call back to check."],
  [ordering, "The shop owner smiling at an order on the phone", "With Sang AI it arrives written",
    "“2 kilo chawal aur ek litre doodh” reaches you as rice, 2 kg and milk, 1 litre."],
  [chai, "The shop owner sitting with a cup of chai", "You accept and pack",
    "The reply goes back in the customer’s language, typed or spoken."],
] as const;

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
      <section className={s.part} aria-labelledby="day">
        <h2 id="day">What changes at your counter</h2>
        <ol className={s.day}>
          {DAY.map(([picture, alt, title, text]) => (
            <li key={title}>
              <Image src={picture} alt={alt} sizes="14rem" />
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className={`${s.part} ${s.marketing}`} aria-labelledby="marketing">
        <h2 id="marketing">Put your offers on every phone</h2>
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

      <section className={`${s.part} ${s.faq}`} aria-labelledby="questions">
        <div>
          <h2 id="questions">Questions shop owners ask</h2>
          <Image className={s.asker} src={oldman} alt="An older shop owner with a phone" sizes="15rem" />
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

      <footer className={s.demo}>
        <h2 id="demo">See it working for your store</h2>
        <p>A short call is all it takes. Tell us what you sell and we will show you.</p>
        <div className={s.actions}>
          <a className={s.call} href={`tel:${phone}`}><PhoneCall aria-hidden="true" />Book a demo call</a>
          <a className={s.call} href={whatsapp} target="_blank" rel="noreferrer">Chat on WhatsApp</a>
        </div>
        <small>Sang AI, for neighbourhood grocery stores. {phone}</small>
      </footer>
    </>
  );
}
