import type { Metadata } from "next";
import "./globals.css";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import ChatAgent from "@/components/ChatAgent";

export const metadata: Metadata = {
  title: "Arteris Smart Sustainable Highways",
  description: "Plataforma de rodovias inteligentes — BR-101/RJ",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body className="flex min-h-screen flex-col antialiased">
        <Header />
        <main className="content mx-auto w-full max-w-[1248px] flex-1 px-4 py-8 md:px-6">
          {children}
        </main>
        <Footer />
        <ChatAgent />
      </body>
    </html>
  );
}
