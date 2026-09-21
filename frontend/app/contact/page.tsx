import { Mail, MapPin } from "lucide-react";

import { SiteFooter } from "@/components/public/site-footer";
import { SiteHeader } from "@/components/public/site-header";

import { ContactForm } from "./contact-form";

export default function ContactPage() {
  return (
    <main className="flex min-h-screen flex-col">
      <SiteHeader />

      <section className="px-6 py-20 md:px-12">
        <h1 className="text-3xl font-bold md:text-4xl">Contact Us</h1>
        <p className="mt-2 max-w-xl text-muted-foreground">
          Have a project in mind? Send us a message and we'll get back to you.
        </p>

        <div className="mt-10 grid grid-cols-1 gap-10 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <ContactForm />
          </div>
          <div className="flex flex-col gap-4 text-sm text-muted-foreground">
            <div className="flex items-start gap-3">
              <Mail className="h-4 w-4 shrink-0" />
              <span>hello@company-management.dev</span>
            </div>
            <div className="flex items-start gap-3">
              <MapPin className="h-4 w-4 shrink-0" />
              <span>Remote-first team</span>
            </div>
          </div>
        </div>
      </section>

      <SiteFooter />
    </main>
  );
}
