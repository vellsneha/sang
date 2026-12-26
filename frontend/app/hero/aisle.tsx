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
            <span aria-hidden="true"><i /><i /><i /><i /><i /></span>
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
