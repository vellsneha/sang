import { Aisle } from "./hero/aisle";
import { Chat } from "./hero/chat";

export const metadata = { title: "Sang AI" };

export default function Landing() {
  return (
    <main>
      <section className="relative h-svh w-full overflow-hidden bg-[#eef1e8]">
        <h1 className="sr-only">Sang AI</h1>
        <Aisle />
        {/* a soft shade at the edges, to settle the eye in the middle */}
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_55%,rgb(20_50_50/0.16))]" />
        <Chat />
      </section>
    </main>
  );
}
