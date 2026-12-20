import { Link } from "react-router";

import type { Situation } from "../../lib/api/generated/model";
import { KIND_LABELS } from "../../lib/situations";

function period(s: Situation): string {
  const fmt = (d: string) => new Date(`${d}T00:00:00`).toLocaleDateString("fr-FR");
  if (s.starts_on && s.ends_on) return `du ${fmt(s.starts_on)} au ${fmt(s.ends_on)}`;
  if (s.starts_on) return `à partir du ${fmt(s.starts_on)}`;
  if (s.ends_on) return `jusqu'au ${fmt(s.ends_on)}`;
  return "";
}

export function SituationList({ situations, empty }: { situations: readonly Situation[]; empty: string }) {
  if (situations.length === 0) return <p className="text-slate-600">{empty}</p>;
  return (
    <ul className="space-y-2">
      {situations.map((s) => (
        <li key={s.uuid} className="rounded border border-slate-200 p-3">
          <Link to={`/situations/${s.uuid}`} className="font-semibold text-jalonia-700 underline">
            {s.title}
          </Link>
          <p className="text-sm text-slate-700">
            {[
              KIND_LABELS[s.kind],
              s.semester_label,
              s.owner && s.kind === "personal" ? `${s.owner.first_name} ${s.owner.last_name}` : null,
              period(s),
            ]
              .filter(Boolean)
              .join(" · ")}
          </p>
          {s.outcomes.length > 0 && (
            <p className="text-xs text-slate-600">AC : {s.outcomes.map((o) => o.code).join(", ")}</p>
          )}
        </li>
      ))}
    </ul>
  );
}
