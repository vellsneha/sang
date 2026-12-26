"use client";

/** One order from message to money. The highlight walks along the steps; hovering or tapping one holds it. */
import { Check, IndianRupee, MessageCircle, ReceiptText, ShoppingBag } from "lucide-react";
import { useEffect, useState } from "react";
import s from "./story.module.css";

const STEPS = [
  {
    Icon: MessageCircle, title: "Customer orders", text: "By text or voice, whenever it suits them.",
    example: <p lang="hi-Latn">“2 kilo chawal, 1 litre doodh”</p>,
  },
  {
    Icon: ReceiptText, title: "It reaches you priced", text: "Written out, with prices from your own list.",
    example: <ul><li>🍚 Rice 2 kg<b>₹120</b></li><li>🥛 Milk 1 L<b>₹60</b></li></ul>,
  },
  {
    Icon: ShoppingBag, title: "You pack it", text: "Accept, pack, and mark it ready for pickup.",
    example: <ul><li><Check aria-hidden="true" />Rice 2 kg</li><li><Check aria-hidden="true" />Milk 1 L</li></ul>,
  },
  {
    Icon: IndianRupee, title: "Collected and paid", text: "They pick it up, you get paid, it is done.",
    example: <ul><li>Paid at the counter<b>₹180</b></li></ul>,
  },
];

export function Flow() {
  const [at, setAt] = useState(0);
  const [held, setHeld] = useState(false);
  useEffect(() => {
    if (held || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timer = setTimeout(() => setAt((at + 1) % STEPS.length), 2200);
    return () => clearTimeout(timer);
  }, [at, held]);

  return (
    <ol className={s.flow} onMouseLeave={() => setHeld(false)}>
      {STEPS.map(({ Icon, title, text, example }, i) => (
        <li key={title} data-reached={i <= at} data-current={i === at}
          onMouseEnter={() => { setHeld(true); setAt(i); }} onClick={() => { setHeld(true); setAt(i); }}>
          <span className={s.node}><Icon aria-hidden="true" strokeWidth={1.5} /></span>
          <div>
            <h3>{title}</h3>
            <p>{text}</p>
            <div className={s.example}>{example}</div>
          </div>
        </li>
      ))}
    </ol>
  );
}
