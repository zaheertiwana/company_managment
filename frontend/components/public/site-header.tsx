import Image from "next/image";
import Link from "next/link";

import { Button } from "@/components/ui/button";

const NAV_LINKS = [
  { href: "/about", label: "About" },
  { href: "/services", label: "Services" },
  { href: "/projects", label: "Projects" },
  { href: "/case-studies", label: "Case Studies" },
  { href: "/team", label: "Team" },
  { href: "/contact", label: "Contact" },
];

export function SiteHeader() {
  return (
    <header className="flex items-center justify-between border-b border-border px-6 py-4 md:px-12">
      <Link href="/" className="flex items-center">
        <Image src="/logo.png" alt="IMTA" width={100} height={100} className="h-10 w-auto" priority />
      </Link>
      <nav className="hidden items-center gap-6 text-sm text-muted-foreground md:flex">
        {NAV_LINKS.map((link) => (
          <Link key={link.href} href={link.href} className="hover:text-foreground">
            {link.label}
          </Link>
        ))}
      </nav>
      <Button asChild size="sm">
        <Link href="/login">Team Login</Link>
      </Button>
    </header>
  );
}
