"use client";

/** Logo, a soft pill of links with a marker on the section being read, and the way to get in touch. */
import { Menu, X } from "lucide-react";
import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import { whatsapp } from "./contact";
import logo from "./logo.png";
import s from "./nav.module.css";

const LINKS = [["about", "How it works"], ["how", "Online shopping"], ["offers", "Marketing"], ["questions", "Questions"]] as const;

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
        <a className={s.brand} href="#top" onClick={close}><Mark /><span><span lang="hi">संग</span> AI</span></a>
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
