"use client";

/** A sample order the visitor can tap through. The steps match the ones on the Orders page. */
import { useState } from "react";
import s from "./story.module.css";

const STEPS = [
  { name: "New", action: "Accept order" },
  { name: "Packing", action: "Ready for pickup" },
  { name: "Ready", action: "Collected and paid" },
  { name: "Done", action: "Try another order" },
];

export function Counter() {
  const [at, setAt] = useState(0);
  return (
    <div className={s.ticket}>
      <ol aria-label="Order progress">
        {STEPS.map((step, i) => (
          <li key={step.name} data-reached={i <= at} aria-current={i === at ? "step" : undefined}>{step.name}</li>
        ))}
      </ol>
      <p className={s.who}><b>Order from Lakshmi</b><span>sample</span></p>
      <ul>
        <li><span aria-hidden="true">🍚</span>Rice, 2 kg<b>₹120</b></li>
        <li><span aria-hidden="true">🥛</span>Milk, 1 L<b>₹60</b></li>
      </ul>
      <p className={s.total}>Total<b>₹180</b></p>
      <button type="button" onClick={() => setAt((at + 1) % STEPS.length)}>{STEPS[at].action}</button>
      <p className="sr-only" role="status">Order is at: {STEPS[at].name}</p>
    </div>
  );
}
