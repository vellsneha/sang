/** Everything below the store: it slides up over the hero as the page scrolls. */
import { Mukta, Tiro_Devanagari_Hindi } from "next/font/google";
import { Icon } from "./icons";
import s from "./story.module.css";

const display = Tiro_Devanagari_Hindi({ subsets: ["latin", "devanagari"], weight: "400", style: ["normal", "italic"], variable: "--display" });
const body = Mukta({ subsets: ["latin", "devanagari"], weight: ["300", "400", "500"], variable: "--body" });

/** Digits with country code, e.g. +919876543210. Set in frontend/.env.local. */
const Medal = ({ name }: { name: React.ComponentProps<typeof Icon>["name"] }) => <span className={s.medal}><Icon name={name} /></span>;

const phone = (process.env.NEXT_PUBLIC_DEMO_PHONE ?? "").replace(/[^\d+]/g, "");

const POSTERS = [
  { lang: "en", offer: "This weekend", item: "Sugar, 1 kg", icon: "basket" as const },
  { lang: "hi", offer: "इस वीकेंड", item: "चीनी, 1 किलो", icon: "spark" as const },
  { lang: "te", offer: "ఈ వారాంతం", item: "చక్కెర, 1 కిలో", icon: "brush" as const },
];

export function Story() {
  return (
    <div className={`${s.story} ${display.variable} ${body.variable}`}>
      <section className={s.part} aria-labelledby="helps">
        <div className={s.head}>
          <h2 id="helps">How AI helps your store</h2>
          <p>It does the listening, writing and designing, so you can look after the counter.</p>
        </div>

        <figure className={s.change}>
          <div>
            <div className={s.voice} aria-hidden="true">
              <Icon name="mic" />
              {[8, 16, 26, 14, 30, 20, 34, 18, 26, 12, 22, 30, 16, 9].map((h, i) => <i key={i} style={{ height: h, animationDelay: `${i * 90}ms` }} />)}
            </div>
            <blockquote lang="hi-Latn">“Bhaiya, 2 kilo cheeni aur ek tel bhej do.”</blockquote>
            <figcaption>What your customer says</figcaption>
          </div>
          <span className={s.arrow} aria-hidden="true"><Icon name="arrow" /></span>
          <div>
            <ul>
              <li><Icon name="basket" /><span>Sugar</span><span>2 kg</span></li>
              <li><Icon name="basket" /><span>Cooking oil</span><span>1 L</span></li>
            </ul>
            <figcaption>What reaches you</figcaption>
          </div>
        </figure>

        <div className={s.points}>
          <div>
            <Medal name="chat" />
            <h3>It understands everyday talk</h3>
            <p>Typed or spoken, in the words your customers already use.</p>
          </div>
          <div>
            <Medal name="list" />
            <h3>It writes the order for you</h3>
            <p>A clear list arrives, ready to accept and pack.</p>
          </div>
          <div>
            <Medal name="language" />
            <h3>It replies in their language</h3>
            <p>Customers read or hear the answer the way they asked.</p>
          </div>
        </div>
      </section>

      <section className={s.part} aria-labelledby="services">
        <div className={s.head}>
          <h2 id="services">What you get</h2>
        </div>
        <dl className={s.rows}>
          <div>
            <dt><Medal name="chat" />Ordering by chat</dt>
            <dd>Your customers order for pickup by text or voice, at any hour.</dd>
          </div>
          <div>
            <dt><Medal name="stock" />Orders and stock in one place</dt>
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
              <Icon name={p.icon} />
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
        </div>
        <dl className={s.rows}>
          <div>
            <dt><Medal name="mic" />Sarvam</dt>
            <dd>Built for Indian languages. It understands messages and voice notes, translates, and speaks the replies.</dd>
          </div>
          <div>
            <dt><Medal name="brush" />Google Gemini</dt>
            <dd>Paints the backgrounds for your posters. Names, prices and photos always come from your own store.</dd>
          </div>
        </dl>
      </section>

      <section className={s.demo} aria-labelledby="demo">
        <Medal name="phone" />
        <h2 id="demo">See it working for your store</h2>
        <p>A short call is all it takes. Tell us what you sell and we will show you.</p>
        {phone ? <a className={s.call} href={`tel:${phone}`}><Icon name="phone" />Book a demo call</a> : (
          <>
            <button type="button" className={s.call} disabled><Icon name="phone" />Book a demo call</button>
            <small>Add your phone number to switch this button on.</small>
          </>
        )}
      </section>
    </div>
  );
}
