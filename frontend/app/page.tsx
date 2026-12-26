import { Aisle } from "./hero/aisle";
import { Chat } from "./hero/chat";

export const metadata = { title: "Sang AI" };

export default function Landing() {
  return (
    <main>
      <section className="relative h-svh w-full overflow-hidden bg-[#f1e2c6]">
        <h1 className="sr-only">Sang AI</h1>
        <Aisle />
        {/* a soft shade at the edges, to settle the eye in the middle */}
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_55%,rgb(70_40_20/0.22))]" />
        <Chat />
      </section>
    </main>
  );
}
