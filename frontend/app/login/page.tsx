"use client";

import { useState } from "react";
import { ErrorNote } from "@/components/shell";
import { api } from "@/lib/api";

export default function Login() {
  const [error, setError] = useState("");
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      await api("/auth/login", { body: Object.fromEntries(form) });
      location.href = "/overview";
    } catch (e: any) {
      setError(e.message);
    }
  }
  return (
    <form method="post" onSubmit={submit} className="card mx-auto mt-16 max-w-sm space-y-3">
      <h1 className="text-xl font-bold">Store login</h1>
      <label>Email<input name="email" type="email" required autoComplete="username" /></label>
      <label>Password<input name="password" type="password" required autoComplete="current-password" /></label>
      <ErrorNote message={error} />
      <button className="btn w-full">Log in</button>
    </form>
  );
}
