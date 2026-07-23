import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ITSupport Simulator AI",
  description: "Train as a real IT support engineer against unlimited AI-generated tickets.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-console-bg text-console-text antialiased">{children}</body>
    </html>
  );
}
