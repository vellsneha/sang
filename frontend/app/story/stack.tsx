"use client";

import { useEffect, useRef } from "react";

/**
 * Lays the sections over one another: each stays put once its end is reached, so the next slides up over it.
 * Anything marked data-reveal gets data-shown the first time enough of it is in view.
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

    const seen = new IntersectionObserver(entries => entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      entry.target.setAttribute("data-shown", "");
      seen.unobserve(entry.target);
    }), { threshold: 0.45 });
    el.querySelectorAll("[data-reveal]").forEach(target => seen.observe(target));
    el.setAttribute("data-armed", ""); // only now may things start hidden

    return () => {
      sizes.disconnect();
      seen.disconnect();
      removeEventListener("resize", place);
    };
  }, []);

  return <div ref={root} className={className}>{children}</div>;
}
