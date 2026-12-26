import "./globals.css";
import { Shell } from "@/components/shell";

export const metadata = { title: "Sang" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body><Shell>{children}</Shell></body>
    </html>
  );
}
