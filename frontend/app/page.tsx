import { Aisle } from "./hero/aisle";
import { Chat } from "./hero/chat";

export const metadata = { title: "Sang AI" };

export default function Landing() {
  return (
    <main>
      <section className="relative h-svh w-full overflow-hidden bg-[#8f565d]">
        <h1 className="sr-only">Sang AI</h1>
        <Aisle>
          <Chat />
        </Aisle>
      </section>
    </main>
  );
}
