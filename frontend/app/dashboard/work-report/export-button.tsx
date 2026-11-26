"use client";

import { useState } from "react";
import { Download } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useToast } from "@/components/ui/toast-provider";

export function WorkReportExportButton({ queryString }: { queryString: string }) {
  const { toast } = useToast();
  const [exporting, setExporting] = useState(false);

  const exportExcel = async () => {
    setExporting(true);
    try {
      const res = await fetch(`/api/reports/work/export?${queryString}`);
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        const message = typeof data?.detail === "string" ? data.detail : "Export failed";
        toast({ variant: "destructive", title: "Export failed", description: message });
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `work-report.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
      toast({ variant: "success", title: "Excel downloaded" });
    } finally {
      setExporting(false);
    }
  };

  return (
    <Button variant="outline" size="sm" onClick={exportExcel} disabled={exporting}>
      <Download className="h-4 w-4" />
      {exporting ? "Exporting..." : "Export Excel"}
    </Button>
  );
}
