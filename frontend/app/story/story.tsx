/** Everything below the store. */
import Image from "next/image";
import { MessageCircle, PhoneCall } from "lucide-react";
import { Mark } from "../nav";
import { Posters } from "./posters";
import s from "./story.module.css";
import list from "./asking.webp";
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
        <h2 id="how-title">From her list to your counter</h2>
        <ol className={s.journey}>
          <li>
            <Image src={list} alt="A customer noting down what she needs" sizes="14rem" />
            <h3>Your customer makes her list</h3>
            <p>Rice, milk, whatever the house is out of, in the words she uses at home.</p>
          </li>
          <li>
            <Image src={ordering} alt="The customer sending her order from her phone" sizes="14rem" />
            <h3>She sends it by chat</h3>
            <p>Typed or spoken: “2 kilo chawal aur ek litre doodh bhej do.”</p>
          </li>
          <li className={s.yours}>
            <Image src={owner} alt="The store owner reading the order on his phone" sizes="14rem" />
            <h3>It reaches you written</h3>
            <dl>
              <div><dt>Rice</dt><dd>2 kg</dd></div>
              <div><dt>Milk</dt><dd>1 L</dd></div>
            </dl>
            <p>You accept and pack. She gets the reply in her language.</p>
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
          <Image className={s.asker} src={oldman} alt="A store owner with his phone" sizes="15rem" />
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
