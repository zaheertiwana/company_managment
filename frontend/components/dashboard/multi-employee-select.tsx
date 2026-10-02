"use client";

import type { Employee } from "@/types";

export function MultiEmployeeSelect({
  employees,
  selected,
  onChange,
  excludeId,
}: {
  employees: Employee[];
  selected: string[];
  onChange: (ids: string[]) => void;
  /** Hide one employee from the list (e.g. don't let a task's... not usually needed, but kept for parity). */
  excludeId?: string;
}) {
  const toggle = (id: string) => {
    if (selected.includes(id)) {
      onChange(selected.filter((x) => x !== id));
    } else {
      onChange([...selected, id]);
    }
  };

  // The Super Admin account oversees the team rather than doing assignable work —
  // it should never show up as something to assign a task/meeting to.
  let options = employees.filter((e) => !e.is_super_admin);
  if (excludeId) options = options.filter((e) => e.id !== excludeId);

  return (
    <div className="flex max-h-40 flex-col gap-1 overflow-y-auto rounded-md border border-border p-2">
      {options.length === 0 && <p className="text-sm text-muted-foreground">No employees available.</p>}
      {options.map((e) => (
        <label key={e.id} className="flex items-center gap-2 rounded px-1.5 py-1 text-sm hover:bg-accent">
          <input type="checkbox" checked={selected.includes(e.id)} onChange={() => toggle(e.id)} />
          {e.full_name}
        </label>
      ))}
    </div>
  );
}
