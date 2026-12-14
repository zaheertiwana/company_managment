import { AlertTriangle } from "lucide-react";

/** Set to true to show the warning and lock the portal; false = normal dashboard. */
export const PORTAL_LOCKED = false;

const WARNING_TITLE = "Payment Pending";
const WARNING_MESSAGE =
  "Access to this portal has been suspended due to outstanding dues. " +
  "Please clear Zaheer's dues to restore access.";

/** Full-screen notice shown in place of the dashboard. No navigation, no actions. */
export function PortalWarning() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-6">
      <div
        role="alert"
        className="w-full max-w-lg rounded-lg border border-destructive/50 bg-destructive/10 p-8 text-center"
      >
        <AlertTriangle className="mx-auto mb-4 h-12 w-12 text-destructive" aria-hidden="true" />
        <h1 className="mb-3 text-2xl font-semibold text-destructive">{WARNING_TITLE}</h1>
        <p className="text-sm leading-relaxed text-foreground">{WARNING_MESSAGE}</p>
      </div>
    </div>
  );
}
