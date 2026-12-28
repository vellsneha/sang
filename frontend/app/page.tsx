import { Anek_Devanagari, Anek_Latin, Anek_Telugu } from "next/font/google";
import { Aisle } from "./hero/aisle";
import { Chat } from "./hero/chat";
import { Hero } from "./hero/hero";
import s from "./hero/hero.module.css";
import { Story } from "./story/story";

export const metadata = { title: "Sang AI" };

/* one family, drawn to match across English, Hindi and Telugu */
const latin = Anek_Latin({ subsets: ["latin"], variable: "--latin" });
const devanagari = Anek_Devanagari({ subsets: ["devanagari"], variable: "--devanagari" });
const telugu = Anek_Telugu({ subsets: ["telugu"], variable: "--telugu" });

export default function Landing() {
  return (
    <main className={`${s.page} ${latin.variable} ${devanagari.variable} ${telugu.variable}`}>
      {/* a reload starts at the store again, not where the last visit left off */}
      <script dangerouslySetInnerHTML={{ __html: `history.scrollRestoration="manual";if(performance.getEntriesByType("navigation")[0]?.type==="reload"){history.replaceState(history.state,"",location.pathname+location.search);scrollTo(0,0)}` }} />
      <header className={s.bar}>
        <a className={s.brand} href="#top">Sang AI</a>
        <a className={s.book} href="#demo">Book a demo</a>
      </header>
      <section id="top" className={s.hero}>
        <Aisle>
          <Chat />
        </Aisle>
        {/* outside the store, so the words and the button are there before it has loaded */}
        <Hero />
      </section>
      <Story />
    </main>
  );
}
