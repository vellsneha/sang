"use client";

import { useEffect, useRef, useState } from "react";
import { createAisle } from "./scene";

export function Aisle() {
  const host = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    try {
      return createAisle(host.current!);
    } catch {
      setFailed(true); // no WebGL
    }
  }, []);
  return (
    <div ref={host} className="absolute inset-0" role="img"
      aria-label="A bright grocery store aisle with stocked shelves and Sang AI banners">
      {failed && <p className="p-8 text-center">This browser can’t show the 3D store.</p>}
    </div>
  );
}
