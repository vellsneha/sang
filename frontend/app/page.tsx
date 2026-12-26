import { Aisle } from "./hero/aisle";
import { Chat } from "./hero/chat";

export const metadata = { title: "Sang AI" };

export default function Landing() {
  return (
    <main>
      <section className="relative h-svh w-full overflow-hidden bg-[#eef1e8]">
        <h1 className="sr-only">Sang AI</h1>
        <Aisle>
          <Chat />
        </Aisle>
      </section>
    </main>
  );
}
