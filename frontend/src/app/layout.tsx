import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "ReachForge — Thoughtful startup outreach", description: "Discover Indian startups and create thoughtful founder outreach." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }
