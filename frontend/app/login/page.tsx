import Image from "next/image";
import { Suspense } from "react";

import { PORTAL_LOCKED, PortalWarning } from "@/components/dashboard/portal-warning";

import { LoginForm } from "./login-form";

export default function LoginPage() {
  // When locked, clicking "Team Login" shows the warning at once — no credential form.
  if (PORTAL_LOCKED) return <PortalWarning />;

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 px-4">
      <Image src="/logo.png" alt="IMTA" width={335} height={199} className="h-24 w-auto" priority />
      <Suspense fallback={null}>
        <LoginForm />
      </Suspense>
    </main>
  );
}
