import Image from "next/image";
import { Suspense } from "react";

import { LoginForm } from "./login-form";

export default function LoginPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 px-4">
      <Image src="/logo.jpg" alt="IMTA" width={160} height={160} className="h-14 w-auto" priority />
      <Suspense fallback={null}>
        <LoginForm />
      </Suspense>
    </main>
  );
}
