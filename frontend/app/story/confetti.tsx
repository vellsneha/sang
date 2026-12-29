/** Paper confetti behind the posters, placed in the open parts of their card. */
import type { CSSProperties } from "react";
import s from "./confetti.module.css";

/* bright enough to show on the dark card */
const COLOURS = ["#e2a93b", "#f7f5f0", "#e0704a", "#9fc7a4"];
/** Across and down the card in percent, shape, colour, turn in degrees. */
const PIECES = [
  [2, 7, "strip", 0, 28], [25, 5, "dot", 2, 0], [31, 14, "curl", 1, -20], [42, 6, "strip", 3, -48], [52, 16, "dot", 0, 0],
  [60, 8, "curl", 2, 35], [67, 24, "strip", 0, 62], [73, 9, "dot", 3, 0], [79, 31, "curl", 0, 15], [85, 13, "strip", 2, -32],
  [91, 27, "dot", 1, 0], [96, 8, "curl", 3, 55], [97, 45, "strip", 0, -40], [63, 37, "dot", 2, 0], [2, 52, "curl", 3, -10],
  [26, 24, "strip", 1, 40], [57, 30, "curl", 0, -60], [97, 80, "dot", 0, 0], [1, 84, "strip", 2, 18], [57, 95, "dot", 3, 0],
] as const;

export function Confetti() {
  return (
    <div className={s.layer} data-mark="" aria-hidden="true">
      {PIECES.map(([x, y, shape, colour, turn], i) => (
        <i key={i} className={s[shape]} style={{ left: `${x}%`, top: `${y}%`, color: COLOURS[colour], rotate: `${turn}deg`, "--i": i } as CSSProperties} />
      ))}
    </div>
  );
}
