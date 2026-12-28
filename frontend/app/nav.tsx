"use client";

/** The floating bar: clear over the store, firmer once the page moves, with a marker on the section being read. */
import { Menu, X } from "lucide-react";
import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import s from "./nav.module.css";
import logo from "./logo.png";
import light from "./logo-light.png";

const LINKS = [["how", "How it works"], ["offers", "Posters"], ["questions", "Questions"]] as const;

/** The company mark. On dark grounds its dark strand is drawn in chalk. */
export const Mark = ({ onDark = false }: { onDark?: boolean }) => (
  <Image className={s.mark} src={onDark ? light : logo} alt="" sizes="6rem" priority={onDark} />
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
        <a className={s.brand} href="#top" onClick={() => setOpen(false)}><Mark onDark />Sang AI</a>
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
