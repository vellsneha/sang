import { Aisle } from "./hero/aisle";
import { Chat } from "./hero/chat";
import { Headline } from "./hero/headline";

export const metadata = { title: "Sang AI" };

export default function Landing() {
  return (
    <main>
      <section className="relative h-svh w-full overflow-hidden bg-[#f2ebdd]">
        <h1 className="sr-only">Sang AI</h1>
        <Aisle>
          <Headline>
            <Chat />
          </Headline>
        </Aisle>
      </section>
    </main>
  );
}
