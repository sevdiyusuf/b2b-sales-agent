import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "B2B Sales Agent",
  description: "AI-powered B2B technical sales operations platform",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="tr">
      <body>{children}</body>
    </html>
  );
}
