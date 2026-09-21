export default function DashboardLoading() {
  return (
    <div className="flex flex-col gap-6">
      <div className="h-7 w-40 animate-pulse rounded bg-secondary" />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="h-20 animate-pulse rounded-lg border border-border bg-secondary/40" />
        ))}
      </div>
      <div className="h-64 animate-pulse rounded-lg border border-border bg-secondary/40" />
    </div>
  );
}
