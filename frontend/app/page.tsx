import { Aisle } from "./hero/aisle";

export const metadata = { title: "Sang AI" };

export default function Landing() {
  return (
    <main>
      <section className="relative h-svh w-full overflow-hidden bg-[#ece8e1]">
        <h1 className="sr-only">Sang AI</h1>
        <Aisle />
      </section>
    </main>
  );
}
