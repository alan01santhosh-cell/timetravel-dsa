import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TimeTravel DSA — Execution Tracer & Complexity Profiler",
  description:
    "Step-by-step Python sys.settrace execution visualizer and empirical Big-O complexity profiler.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="bg-zinc-950 text-zinc-100 antialiased selection:bg-emerald-500/30 selection:text-emerald-200">
        {children}
      </body>
    </html>
  );
}
