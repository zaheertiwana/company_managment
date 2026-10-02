import Image from "next/image";
import { Suspense } from "react";

import { LoginForm } from "./login-form";

export default function LoginPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 px-4">
      <Image src="/logo.png" alt="IMTA" width={335} height={199} className="h-24 w-auto" priority />
      <Suspense fallback={null}>
        <LoginForm />
      </Suspense>
    </main>
  );
}
