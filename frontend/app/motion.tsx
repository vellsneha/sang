"use client";

/** One kind of movement for the whole page: things rise into place, and key words get their colour, as they are reached. */
import { useEffect } from "react";

export function Motion() {
  useEffect(() => {
    const page = document.querySelector<HTMLElement>("main[data-landing]");
    // without this attribute everything is simply there
    if (!page || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const watch = new IntersectionObserver(entries => {
      for (const { target, isIntersecting } of entries) {
        if (!isIntersecting) continue;
        target.setAttribute("data-seen", "");
        watch.unobserve(target);
      }
    }, { rootMargin: "0px 0px -12% 0px" });
    page.setAttribute("data-motion", "");
    page.querySelectorAll("[data-rise], [data-mark]").forEach(el => watch.observe(el));
    return () => {
      watch.disconnect();
      page.removeAttribute("data-motion");
    };
  }, []);
  return null;
}
