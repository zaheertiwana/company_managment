import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "IMTA",
  description: "IMTA operations platform — projects, employees, clients, and history.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
