"use client";

import { useEffect, useRef } from "react";

/**
 * Lays the sections over one another: each stays put once its end is reached, so the next slides up over it.
 * Each arrives curved and squares off as it climbs (--arch, 1 to 0), and its paper layers fan out on the way (--lift).
 * Anything marked data-reveal gets data-shown when enough of it is in view, and loses it once it is back below the screen.
 */
export function Stack({ className, children }: { className: string; children: React.ReactNode }) {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current!;
    const sheets = [...el.children] as HTMLElement[];
    const place = () => sheets.forEach(sheet => { sheet.style.top = `${innerHeight - sheet.offsetHeight}px`; });
    const sizes = new ResizeObserver(place); // an opened question makes its section taller
    sheets.forEach(sheet => sizes.observe(sheet));
    addEventListener("resize", place);

    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let frame = 0;
    const bend = () => {
      frame = 0;
      sheets.forEach((sheet, i) => {
        const at = sheet.getBoundingClientRect().top / innerHeight;
        const climb = still ? 0 : Math.min(Math.max(at, 0), 1);
        sheet.style.setProperty("--arch", climb.toFixed(3));
        // nothing peeks over the store until the first sheet starts to move
        sheet.style.setProperty("--lift", `${i === 0 && at > 0.999 ? 0 : Math.round(10 + 26 * Math.sin(Math.PI * climb))}px`);
      });
    };
    const scrolled = () => { frame ||= requestAnimationFrame(bend); };
    addEventListener("scroll", scrolled, { passive: true });
    bend();

    const seen = new IntersectionObserver(entries => entries.forEach(entry => {
      if (entry.intersectionRatio >= 0.3) entry.target.setAttribute("data-shown", "");
      else if (!entry.isIntersecting && entry.boundingClientRect.top > 0) entry.target.removeAttribute("data-shown");
    }), { threshold: [0, 0.3] });
    el.querySelectorAll("[data-reveal]").forEach(target => seen.observe(target));
    el.setAttribute("data-armed", ""); // only now may things start hidden

    return () => {
      sizes.disconnect();
      seen.disconnect();
      removeEventListener("resize", place);
      removeEventListener("scroll", scrolled);
      cancelAnimationFrame(frame);
    };
  }, []);

  return <div ref={root} className={className}>{children}</div>;
}
