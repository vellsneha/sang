"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";
import { api, type Me } from "@/lib/api";

const MeContext = createContext<Me | null>(null);
export const useMe = () => useContext(MeContext)!;

const LINKS = [["/overview", "Overview"], ["/products", "Products"], ["/studio", "Marketing Studio"],
  ["/campaigns", "Campaigns"], ["/chat", "Test chat"], ["/orders", "Orders"], ["/requests", "Requests"],
  ["/imports", "Imports"]];

/** Pages anyone can open: no login and no dashboard menu. */
const PUBLIC = ["/", "/login"];

export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const [me, setMe] = useState<Me | null>(null);
  useEffect(() => {
    if (!PUBLIC.includes(path)) api<Me>("/auth/me").then(setMe).catch(() => {});
  }, [path]);

  if (PUBLIC.includes(path)) return <>{children}</>;
  if (!me) return <p className="p-8">Loading…</p>;
  return (
    <MeContext.Provider value={me}>
      <nav className="flex flex-wrap items-center gap-1 border-b border-slate-200 bg-white px-3 py-2">
        {LINKS.map(([href, label]) => (
          <Link key={href} href={href}
            className={`rounded-md px-3 py-2 text-sm font-medium ${path === href ? "bg-emerald-100 text-emerald-900" : ""}`}>
            {label}
          </Link>
        ))}
        <button className="ml-auto px-3 py-2 text-sm underline"
          onClick={async () => { await api("/auth/logout", { method: "POST" }); location.href = "/login"; }}>
          Log out {me.name}
        </button>
      </nav>
      <main className="mx-auto max-w-5xl p-4">{children}</main>
    </MeContext.Provider>
  );
}

export function ErrorNote({ message }: { message: string }) {
  return message ? <p role="alert" className="my-2 rounded-md bg-red-50 p-3 text-red-800">{message}</p> : null;
}
