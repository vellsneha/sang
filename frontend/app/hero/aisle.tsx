"use client";

import { useEffect, useRef, useState } from "react";
import s from "./loading.module.css";

/** The 3D store. It arrives by itself; the words and then whatever is passed in come once it has settled. */
export function Aisle({ children }: { children: React.ReactNode }) {
  const host = useRef<HTMLDivElement>(null);
  const [state, setState] = useState<"loading" | "entering" | "ready" | "failed">("loading");
  const visible = state === "entering" || state === "ready";
  const [late, setLate] = useState(false); // a very slow connection still gets the words
  const settled = state === "ready" || state === "failed" || late;

  useEffect(() => {
    const timer = setTimeout(() => setLate(true), 10000);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    let dispose: (() => void) | undefined, gone = false, timer = 0;
    // The 3D code is fetched separately, so the page and the loading screen don't wait for it.
    const scene = import("./scene");
    // Building the store blocks the page for a moment, so let the loading screen paint first.
    const frame = requestAnimationFrame(() => {
      timer = window.setTimeout(async () => {
        try {
          const { createAisle } = await scene;
          if (!gone) dispose = createAisle(host.current!, () => setState("entering"), () => setState("ready"));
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
      <div ref={host} className={`absolute inset-0 overflow-hidden rounded-[inherit] transition-opacity duration-1000 ease-out ${visible ? "" : "opacity-0"}`}
        role="img" aria-label="A grocery store aisle in the evening, with stocked shelves and the street beyond the door" />
      <div className={`${s.loading} rounded-[inherit] ${visible ? s.done : ""}`} role="status">
        {/* a plain dark panel until the store is drawn; screen readers are still told what is happening */}
        {state === "failed" ? <p>This browser can’t show the 3D store.</p> : <span className="sr-only">{visible ? "" : "Opening the store…"}</span>}
      </div>
      {/* a soft shade at the edges, to settle the eye in the middle */}
      <div className="pointer-events-none absolute inset-0 rounded-[inherit] bg-[radial-gradient(ellipse_at_center,transparent_55%,rgb(8_20_22/0.28))]" />
      {settled && (
        <>
          <span data-ready="" hidden />
          {children}
        </>
      )}
    </>
  );
}
