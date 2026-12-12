import { Link } from "react-router";

import { useV1JuriesList } from "../../lib/api/generated/endpoints/v1/v1";

const fullName = (u: { first_name: string; last_name: string }) => `${u.first_name} ${u.last_name}`;

/** File du jury : les PAÉ finaux affectés aux jurys dont le lecteur est membre ; lisibles une fois remis. */
export function MyJuries({ me }: { me: string }) {
  const juries = useV1JuriesList();
  const mine = (juries.data ?? []).filter((j) => j.members.some((m) => m.uuid === me));
  if (mine.length === 0) return null;
  return (
    <section aria-labelledby="titre-mes-jurys" className="space-y-3 rounded-lg border border-trait bg-white p-5">
      <h2 id="titre-mes-jurys" className="font-display text-xl font-bold">
        Mes jurys
      </h2>
      {mine.map((j) => (
        <section key={j.uuid} aria-label={j.name} className="space-y-1">
          <h3 className="font-semibold">
            {j.name} <span className="font-normal text-slate-600">· {j.request_title}</span>
            {j.deadline && <span className="font-normal text-slate-600"> · à évaluer avant le {new Date(j.deadline).toLocaleDateString("fr-FR")}</span>}
          </h3>
          {j.finals.length === 0 ? (
            <p className="text-sm text-slate-600">Aucun PAÉ final affecté pour l'instant.</p>
          ) : (
            <ul className="space-y-0.5 text-sm">
              {j.finals.map((f) => (
                <li key={f.uuid}>
                  {f.readable ? (
                    <Link to={`/pae-final/${f.uuid}`} className="text-vernis underline">
                      {fullName(f.student)}
                    </Link>
                  ) : (
                    fullName(f.student)
                  )}{" "}
                  <span className="text-slate-600">
                    {f.readable && f.submitted_at
                      ? `remis le ${new Date(f.submitted_at).toLocaleDateString("fr-FR")}, ${f.assessed}/${f.parts} compétence${f.parts > 1 ? "s" : ""} évaluée${f.assessed > 1 ? "s" : ""}`
                      : "pas encore remis"}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      ))}
    </section>
  );
}
