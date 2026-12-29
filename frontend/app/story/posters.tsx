/** Three sample posters, one in each size the Studio makes, with our own flat artwork. */
import { Ramabhadra, Yatra_One } from "next/font/google";
import s from "./posters.module.css";

export const painted = Yatra_One({ subsets: ["latin", "devanagari"], weight: "400" });
const telugu = Ramabhadra({ subsets: ["telugu", "latin"], weight: "400" });

const Tomatoes = () => (
  <svg viewBox="0 0 200 160" aria-hidden="true">
    <ellipse cx="100" cy="148" rx="82" ry="9" fill="#000" opacity=".18" />
    {/* the back of the bowl */}
    <ellipse cx="100" cy="92" rx="88" ry="17" fill="#6f4320" />
    {[[66, 68, 27], [136, 70, 26], [101, 49, 29], [42, 87, 23], [159, 89, 22], [82, 88, 29], [123, 90, 28]].map(([x, y, r]) => (
      <g key={x}>
        <ellipse cx={x} cy={y} rx={r} ry={r * 0.9} fill="#c92f22" />
        <ellipse cx={x - r * 0.1} cy={y - r * 0.12} rx={r * 0.84} ry={r * 0.72} fill="#e14430" />
        <ellipse cx={x - r * 0.45} cy={y - r * 0.38} rx={r * 0.16} ry={r * 0.24} fill="#ff9b82" transform={`rotate(38 ${x - r * 0.45} ${y - r * 0.38})`} />
        {/* five leaves and a stalk, seen from a little above */}
        <path transform={`translate(${x} ${y - r * 0.66}) scale(${r / 30})`} fill="#3f7d34" d="M0-3 4-10 4-2 15-4 6 2 10 10 1 4-7 10-5 2-15-3-4-3-3-10Z" />
        <path d={`M${x} ${y - r * 0.68}q1 ${-r * 0.2} ${r * 0.16} ${-r * 0.32}`} stroke="#2c5c27" strokeWidth="3.4" strokeLinecap="round" fill="none" />
      </g>
    ))}
    {/* the front of the bowl, turned wood */}
    <path d="M12 92c0 36 34 56 88 56s88-20 88-56c-16 14-48 20-88 20s-72-6-88-20Z" fill="#a8692f" />
    <path d="M22 110c16 14 44 21 78 21s62-7 78-21M40 129c16 8 36 12 60 12s44-4 60-12" stroke="#8a5424" strokeWidth="2.5" fill="none" strokeLinecap="round" />
    <path d="M12 92c16 14 48 20 88 20s72-6 88-20" stroke="#d09a55" strokeWidth="5" fill="none" strokeLinecap="round" />
  </svg>
);

const Oil = () => (
  <svg viewBox="0 0 200 200" aria-hidden="true">
    <ellipse cx="100" cy="188" rx="76" ry="9" fill="#000" opacity=".16" />
    {Array.from({ length: 12 }, (_, i) => <ellipse key={i} cx="142" cy="112" rx="11" ry="24" fill="#f6b21f" transform={`rotate(${i * 30} 142 140)`} />)}
    <circle cx="142" cy="140" r="22" fill="#6b3a17" />
    <rect x="66" y="14" width="30" height="20" rx="5" fill="#c4372b" />
    <path d="M68 34h26l3 20q23 10 23 34v88q0 12-12 12H54q-12 0-12-12V88q0-24 23-34z" fill="#ffd34d" />
    <path d="M54 92q0-20 16-30" stroke="#fff3bd" strokeWidth="7" strokeLinecap="round" fill="none" />
    <rect x="42" y="104" width="78" height="52" fill="#fdf6e6" />
    <path d="M81 114q16 18 0 30q-16-12 0-30z" fill="#2f7a3f" />
  </svg>
);

const Sugar = () => (
  <svg viewBox="0 0 200 180" aria-hidden="true">
    <ellipse cx="100" cy="166" rx="84" ry="10" fill="#000" opacity=".16" />
    <path d="M62 52q-34 44-30 90q2 24 30 24h66q30 0 31-24q3-48-31-90z" fill="#d9a25b" />
    <path d="M62 52l-10-30q22 12 34-2q10 16 24 0q10 14 30 2l-12 30z" fill="#e6b673" />
    <rect x="60" y="48" width="70" height="11" rx="5" fill="#8a4b22" />
    <rect x="62" y="86" width="66" height="46" rx="8" fill="#fdf6e6" />
    <path d="M81 100h13v13H81zM98 108h13v13H98z" fill="#b9d8ea" />
    {[[146, 140], [163, 148], [150, 154]].map(([x, y]) => <rect key={x} x={x} y={y} width="17" height="15" rx="3" fill="#fff" />)}
  </svg>
);

/** The offer: old price struck out, new price, and what the customer saves. */
const Deal = ({ was, now, save }: { was: string; now: string; save: string }) => (
  <span className={s.deal}>
    <span className={s.burst}><s>{was}</s><b>{now}</b></span>
    <em className={s.save}>{save}</em>
  </span>
);

export function Posters() {
  return (
    <div className={s.wall} role="img" aria-label="Sample posters: tomatoes in WhatsApp status size, cooking oil in square size in Hindi, sugar in landscape size in Telugu, each showing the old price, the offer price and the saving">
      <figure className={s.status}>
        <div className={`${s.poster} ${s.tomato}`}>
          <p className={`${s.shop} ${painted.className}`}>Lakshmi Stores</p>
          <p className={`${s.shout} ${painted.className}`}>Fresh today</p>
          <Tomatoes />
          <p className={s.item}>Tomatoes, 1 kg</p>
          <Deal was="₹40" now="₹29" save="Save ₹11" />
        </div>
        <figcaption>WhatsApp status</figcaption>
      </figure>

      <figure className={s.square}>
        <div className={`${s.poster} ${s.oil}`} lang="hi">
          <p className={`${s.shout} ${painted.className}`}>इस वीकेंड</p>
          <Oil />
          <p className={s.item}>सूरजमुखी तेल, 1 लीटर</p>
          <Deal was="₹150" now="₹129" save="₹21 की बचत" />
        </div>
        <figcaption>Square</figcaption>
      </figure>

      <figure className={s.landscape}>
        <div className={`${s.poster} ${s.sugar} ${telugu.className}`} lang="te">
          <Sugar />
          <div>
            <p className={s.shout}>పండగ ఆఫర్</p>
            <p className={s.item}>చక్కెర, 1 కిలో</p>
            <Deal was="₹55" now="₹46" save="₹9 ఆదా" />
          </div>
        </div>
        <figcaption>Landscape</figcaption>
      </figure>
    </div>
  );
}
