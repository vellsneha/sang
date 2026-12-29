"use client";

import { useEffect, useRef, useState } from "react";
import s from "./loading.module.css";

/** How long the loading flower stays at least, in milliseconds, even when the store is ready sooner. */
const FLOWER = 2500;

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
    const showAt = performance.now() + FLOWER;
    // The 3D code is fetched separately, so the page and the loading screen don't wait for it.
    const scene = import("./scene");
    // Building the store blocks the page for a moment, so let the loading screen paint first.
    const frame = requestAnimationFrame(() => {
      timer = window.setTimeout(async () => {
        try {
          const { createAisle } = await scene;
          if (!gone) dispose = createAisle(host.current!, () => setState("entering"), () => setState("ready"), showAt);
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
      <div ref={host} className={`absolute inset-0 transition-opacity duration-1000 ease-out ${visible ? "" : "opacity-0"}`}
        role="img" aria-label="A grocery store aisle in the evening, with stocked shelves and the street beyond the door" />
      <div className={`${s.loading} ${visible ? s.done : ""}`} role="status">
        {state === "failed" ? <p>This browser can’t show the 3D store.</p> : (
          <>
            {/* a marigold opening ring by ring */}
            <svg viewBox="-30 -30 60 60" aria-hidden="true">
              {([[12, 19, 8, "#dc9a3c"], [9, 11, 7, "#e8b04b"], [1, 0, 7, "#c4772c"]] as const).map(([count, at, size, fill], ring) => (
                <g key={ring} style={{ animationDelay: `${(2 - ring) * 0.15}s` }} fill={fill}>
                  {Array.from({ length: count }, (_, i) => (
                    <circle key={i} r={size} cx={at * Math.round(Math.cos(i / count * 2 * Math.PI) * 1000) / 1000}
                      cy={at * Math.round(Math.sin(i / count * 2 * Math.PI) * 1000) / 1000} />
                  ))}
                </g>
              ))}
            </svg>
            <p>{visible ? "" : "Opening the store…"}</p>
          </>
        )}
      </div>
      {/* a soft shade at the edges, to settle the eye in the middle */}
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_55%,rgb(8_20_22/0.28))]" />
      {settled && (
        <>
          <span data-ready="" hidden />
          {children}
        </>
      )}
    </>
  );
}
