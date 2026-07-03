"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, X } from "lucide-react";

const links = [
  { href: "/apresentacao", label: "Apresentação" },
  { href: "/dashboard", label: "Dashboard ESG" },
  { href: "/mapa", label: "Mapa Inteligente" },
  { href: "/riscos", label: "Predição de Riscos" },
  { href: "/simulador", label: "Simulador" },
  { href: "/esg", label: "ESG & ODS" },
];

export default function Header() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <header id="header" className="sticky top-0 z-50 border-b border-[#D7D7D7] bg-white pt-6 shadow-sm">
      <nav className="mx-auto flex max-w-[1400px] items-center justify-between px-4 pb-4 md:px-6">
        <Link href="/apresentacao" className="shrink-0">
          <Image
            src="/brand/arteris-logo.svg"
            alt="Arteris"
            width={152}
            height={30}
            className="h-[21px] w-[105px] md:h-[26px] md:w-[130px]"
            priority
          />
        </Link>

        <button
          type="button"
          className="rounded-lg p-2 text-arteris-green md:hidden"
          onClick={() => setOpen((v) => !v)}
          aria-label={open ? "Fechar menu" : "Abrir menu"}
        >
          {open ? <X size={24} /> : <Menu size={24} />}
        </button>

        <ul
          className={`${
            open ? "flex" : "hidden"
          } absolute left-0 right-0 top-full flex-col gap-1 border-b border-[#D7D7D7] bg-white px-4 py-3 shadow-md md:static md:flex md:flex-row md:flex-wrap md:items-center md:justify-end md:gap-0 md:border-0 md:p-0 md:shadow-none`}
        >
          {links.map(({ href, label }) => {
            const active = pathname === href;
            return (
              <li key={href}>
                <Link
                  href={href}
                  onClick={() => setOpen(false)}
                  className={`block px-3 py-2 text-sm font-medium transition md:py-1 ${
                    active
                      ? "text-arteris-green underline decoration-2 underline-offset-4"
                      : "text-black hover:text-arteris-green"
                  }`}
                >
                  {label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
    </header>
  );
}
