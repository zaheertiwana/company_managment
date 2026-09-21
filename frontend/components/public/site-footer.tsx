import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="border-t border-border px-6 py-10 text-sm text-muted-foreground md:px-12">
      <div className="flex flex-col items-center justify-between gap-4 md:flex-row">
        <p>© {new Date().getFullYear()} Company Management. All rights reserved.</p>
        <div className="flex gap-6">
          <Link href="/about" className="hover:text-foreground">About</Link>
          <Link href="/services" className="hover:text-foreground">Services</Link>
          <Link href="/projects" className="hover:text-foreground">Projects</Link>
          <Link href="/contact" className="hover:text-foreground">Contact</Link>
        </div>
      </div>
    </footer>
  );
}
