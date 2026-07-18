import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Python智能学习平台",
  description: "游戏化Python学习平台 - 学、练、战一体的编程学习体验",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN" className="h-full">
      <body className="min-h-full bg-[var(--bg-base-default)] text-[var(--text-default)]">
        {children}
      </body>
    </html>
  );
}
