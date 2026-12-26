"use client";

import { useEffect, useRef, useState } from "react";
import s from "./loading.module.css";

/** The 3D store. Whatever is passed in appears on top of it only once the store is there. */
export function Aisle({ children }: { children: React.ReactNode }) {
  const host = useRef<HTMLDivElement>(null);
  const [state, setState] = useState<"loading" | "ready" | "failed">("loading");

  useEffect(() => {
    let dispose: (() => void) | undefined, gone = false, timer = 0;
    // The 3D code is fetched separately, so the page and the loading screen don't wait for it.
    const scene = import("./scene");
    // Building the store blocks the page for a moment, so let the loading screen paint first.
    const frame = requestAnimationFrame(() => {
      timer = window.setTimeout(async () => {
        try {
          const { createAisle } = await scene;
          if (!gone) dispose = createAisle(host.current!, () => setState("ready"));
        } catch {
          setState("failed"); // no WebGL, or the download failed
        }
      });
    });
    return () => {
      gone = true;
      cancelAnimationFrame(frame);
      clearTimeout(timer);
      dispose?.();
    };
  }, []);

  return (
    <>
      <div ref={host} className={`absolute inset-0 transition-opacity duration-500 ${state === "ready" ? "" : "opacity-0"}`}
        role="img" aria-label="A bright grocery store aisle with stocked shelves and Sang AI banners" />
      <div className={`${s.loading} ${state === "ready" ? s.done : ""}`} role="status">
        {state === "failed" ? <p>This browser can’t show the 3D store.</p> : (
          <>
            {/* a lotus whose petals open and close */}
            <svg viewBox="-30 -24 60 44" aria-hidden="true">
              <path className={s.outer} d="M0 11C-9 14-21 9-25-1C-16-4-6 1 0 11Z" />
              <path className={s.outer} d="M0 11C9 14 21 9 25-1C16-4 6 1 0 11Z" />
              <path className={s.inner} d="M0 11C-12 7-18-3-17-13C-8-9-1-1 0 11Z" />
              <path className={s.inner} d="M0 11C12 7 18-3 17-13C8-9 1-1 0 11Z" />
              <path d="M0 11C-9 3-9-10 0-19C9-10 9 3 0 11Z" />
            </svg>
            <p>{state === "ready" ? "" : "Opening the store…"}</p>
          </>
        )}
      </div>
      {/* a soft shade at the edges, to settle the eye in the middle */}
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_55%,rgb(20_50_50/0.16))]" />
      {state !== "loading" && children}
    </>
  );
}
