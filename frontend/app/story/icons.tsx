/** One family of line icons, drawn on a 32px grid. */
const PATHS = {
  chat: "M5 7h22v15H14l-6 5v-5H5z M11 13h10 M11 17h6",
  mic: "M16 4a4 4 0 0 0-4 4v7a4 4 0 0 0 8 0V8a4 4 0 0 0-4-4z M8 15a8 8 0 0 0 16 0 M16 23v5 M11 28h10",
  list: "M8 4h16v24l-3-2-2.5 2-2.5-2-2.5 2-2.5-2-3 2z M12 11h8 M12 16h8 M12 21h5",
  language: "M5 6h15v11h-8l-4 4v-4H5z M20 12h7v11h-3v4l-4-4h-6v-2 M9 14l3.500-6 3.500 6 M10.500 12h4",
  basket: "M5 13h22l-3 14H8z M10 13l5-8 M22 13l-5-8 M12 18v4 M16 18v4 M20 18v4",
  stock: "M5 27h22 M7 27V15h8v12 M17 27V9h8v18 M10 19h2 M20 13h2 M20 17h2",
  poster: "M7 28V12a9 9 0 0 1 18 0v16z M12 22h8 M16 9l1.200 3 3 1.200-3 1.200-1.200 3-1.200-3-3-1.200 3-1.200z",
  phone: "M9 5l5 1 2 6-3 2c1.500 3 4 5.500 7 7l2-3 6 2 1 5c-1 2-3 2.500-5 2C13 25 7 17 7 9c0-2 .500-3 2-4z",
  spark: "M14 5l2.500 8.500L25 16l-8.500 2.500L14 27l-2.500-8.500L3 16l8.500-2.500z M25 4v6 M22 7h6",
  arrow: "M4 16h23 M19 8l8 8-8 8",
  brush: "M27 5L15 17 M17 19l-4-4c-4 0-5 3-5.500 6S6 26 4 27c5 1 13 1 13-8z",
};

export type IconName = keyof typeof PATHS;

export function Icon({ name }: { name: IconName }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}
