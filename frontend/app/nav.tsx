"use client";

/** The floating bar: clear over the store, firmer once the page moves, with a marker on the section being read. */
import { Menu, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import s from "./nav.module.css";

const LINKS = [["how", "How it works"], ["offers", "Posters"], ["questions", "Questions"]] as const;

/** A speech bubble with a voice inside it: order by text or by voice. */
export const Mark = () => (
  <svg className={s.mark} viewBox="0 0 32 32" aria-hidden="true">
    <path d="M6 3h20a5 5 0 0 1 5 5v12a5 5 0 0 1-5 5H14l-8 6v-6a5 5 0 0 1-5-5V8a5 5 0 0 1 5-5Z" fill="#e2a93b" />
    <path d="M9 12v4M13.700 9v10M18.400 11v6M23 13v2" stroke="#0e2c30" strokeWidth="2.6" strokeLinecap="round" />
  </svg>
);

export function Nav() {
  const [active, setActive] = useState("");
  const [moved, setMoved] = useState(false);
  const [open, setOpen] = useState(false);
  const list = useRef<HTMLUListElement>(null);
  const marker = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const read = () => {
      setMoved(scrollY > 24);
      // the section being read is the last one whose top has passed the upper part of the screen
      let now = "";
      for (const id of [...LINKS.map(([id]) => id), "demo"]) {
        const section = document.getElementById(id);
        if (section && section.getBoundingClientRect().top < innerHeight * 0.45) now = id;
      }
      setActive(now);
    };
    const escape = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    read();
    addEventListener("scroll", read, { passive: true });
    addEventListener("keydown", escape);
    return () => {
      removeEventListener("scroll", read);
      removeEventListener("keydown", escape);
    };
  }, []);

  useEffect(() => {
    const place = () => {
      const link = list.current?.querySelector<HTMLElement>("[aria-current]");
      const pill = marker.current!;
      pill.style.opacity = link ? "1" : "0";
      if (link) Object.assign(pill.style, { width: `${link.offsetWidth}px`, translate: `${link.offsetLeft}px 0` });
    };
    place();
    addEventListener("resize", place);
    return () => removeEventListener("resize", place);
  }, [active]);

  const links = LINKS.map(([id, label]) => (
    <li key={id}>
      <a href={`#${id}`} aria-current={active === id ? "location" : undefined} onClick={() => setOpen(false)}>{label}</a>
    </li>
  ));

  return (
    <header className={s.wrap}>
      <div className={s.bar} data-moved={moved || open}>
        <a className={s.brand} href="#top" onClick={() => setOpen(false)}><Mark />Sang AI</a>
        <nav className={s.links} aria-label="Main">
          <span ref={marker} className={s.marker} aria-hidden="true" />
          <ul ref={list}>{links}</ul>
        </nav>
        <a className={s.book} href="#demo" onClick={() => setOpen(false)}>Book a demo</a>
        <button type="button" className={s.toggle} aria-expanded={open} aria-controls="menu" aria-label={open ? "Close menu" : "Open menu"}
          onClick={() => setOpen(!open)}>
          {open ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
        </button>
        <span className={s.progress} aria-hidden="true" />
      </div>
      {open && (
        <nav id="menu" className={s.menu} aria-label="Main">
          <ul>{links}</ul>
          <a className={s.book} href="#demo" onClick={() => setOpen(false)}>Book a demo</a>
        </nav>
      )}
    </header>
  );
}
