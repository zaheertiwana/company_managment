"use client";

import { useEffect } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export default function DashboardError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <Card>
      <CardContent className="flex flex-col items-center gap-3 p-10 text-center">
        <p className="font-medium">This page couldn't load.</p>
        <p className="text-sm text-muted-foreground">
          {error.message || "An unexpected error occurred while loading this section."}
        </p>
        <Button onClick={reset} size="sm">
          Try Again
        </Button>
      </CardContent>
    </Card>
  );
}
