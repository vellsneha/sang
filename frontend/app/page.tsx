import { Aisle } from "./hero/aisle";
import { Chat } from "./hero/chat";
import { Headline } from "./hero/headline";
import { Story } from "./story/story";

export const metadata = { title: "Sang AI" };

export default function Landing() {
  return (
    <main>
      {/* stays put while the rest of the page slides up over it */}
      <section className="sticky top-0 h-svh w-full overflow-hidden bg-[#f2ebdd]">
        <h1 className="sr-only">Sang AI</h1>
        <Aisle>
          <Headline>
            <Chat />
          </Headline>
        </Aisle>
      </section>
      <Story />
    </main>
  );
}
