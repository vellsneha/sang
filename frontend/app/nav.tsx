"use client";

/** Logo, a soft pill of links with a marker on the section being read, and the way to get in touch. */
import { Menu, X } from "lucide-react";
import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import { whatsapp } from "./contact";
import logo from "./logo.png";
import s from "./nav.module.css";

const LINKS = [["about", "How it works"], ["how", "Online shopping"], ["offers", "Marketing"], ["questions", "Questions"]] as const;

/** "Sang" lettered like Hindi writing: English letters hanging from one headline stroke. */
export function Name() {
  return (
    <span>
      <svg className={s.name} viewBox="0 0 186 100" role="img" aria-label="Sang" fill="none" stroke="currentColor" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round">
        <path strokeLinecap="square" d="M7 14H180" />
        <path d="M41 31C35 20 10 20 10 35C10 48 41 45 41 58C41 74 14 76 7 63" />
        {/* no stem rises to the line, or a would read as d and n as h; the a has its two-storey shape */}
        <path d="M58 29C66 20 83 21 83 39V70M83 47C70 40 55 46 55 58C55 74 76 74 83 61" />
        <path d="M105 27V70M105 40C110 20 132 20 132 43V70" />
        <path d="M175 27V81C175 97 157 98 149 89M175 37C164 19 148 27 148 47C148 72 168 74 175 60" />
      </svg>{" "}
      AI
    </span>
  );
}

export const Mark = () => <Image className={s.mark} src={logo} alt="" sizes="6rem" />;

export function Nav() {
  const [active, setActive] = useState("");
  const [open, setOpen] = useState(false);
  const list = useRef<HTMLUListElement>(null);
  const marker = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const read = () => {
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

  const close = () => setOpen(false);
  const links = LINKS.map(([id, label]) => (
    <li key={id}>
      <a href={`#${id}`} aria-current={active === id ? "location" : undefined} onClick={close}>{label}</a>
    </li>
  ));

  return (
    <header className={s.wrap}>
      <div className={s.bar}>
        <a className={s.brand} href="#top" onClick={close}><Mark /><Name /></a>
        <nav className={s.links} aria-label="Main">
          <span ref={marker} className={s.marker} aria-hidden="true" />
          <ul ref={list}>{links}</ul>
        </nav>
        <div className={s.actions}>
          <a className={s.plain} href={whatsapp} target="_blank" rel="noreferrer">WhatsApp us</a>
          <a className={s.book} href="#demo" onClick={close}>Book a demo</a>
          <button type="button" className={s.toggle} aria-expanded={open} aria-controls="menu" aria-label={open ? "Close menu" : "Open menu"}
            onClick={() => setOpen(!open)}>
            {open ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
          </button>
        </div>
      </div>
      {open && (
        <nav id="menu" className={s.menu} aria-label="Main">
          <ul>{links}</ul>
          <a className={s.book} href="#demo" onClick={close}>Book a demo</a>
        </nav>
      )}
    </header>
  );
}
