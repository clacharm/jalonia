import { Link } from "react-router";

import { useV1EnrollmentsList } from "../../lib/api/generated/endpoints/v1/v1";

/** Étudiants inscrits (actifs) à un semestre. */
export function EnrollmentTable({ semester }: { semester: string }) {
  const enrollments = useV1EnrollmentsList({ semester, status: "active" });

  if (enrollments.isError) return <p role="alert">Impossible de charger les étudiants.</p>;
  if (!enrollments.data) return <p role="status">Chargement des étudiants…</p>;
  const rows = enrollments.data.results;
  if (rows.length === 0) return <p>Aucun étudiant inscrit à ce semestre.</p>;

  return (
    <table className="w-full border-collapse text-left text-sm">
      <caption className="mb-2 text-left text-slate-700">{enrollments.data.count} étudiant(s)</caption>
      <thead>
        <tr className="border-b border-slate-300">
          <th scope="col" className="py-1 pr-4">Nom</th>
          <th scope="col" className="py-1 pr-4">Prénom</th>
          <th scope="col" className="py-1 pr-4">E-mail</th>
          <th scope="col" className="py-1 pr-4">Parcours</th>
          <th scope="col" className="py-1">Groupes</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((e) => (
          <tr key={e.uuid} className="border-b border-slate-100">
            <td className="py-1 pr-4">
              <Link to={`/etudiants/${e.student.uuid}`} className="text-jalonia-700 underline">
                {e.student.last_name}
              </Link>
            </td>
            <td className="py-1 pr-4">{e.student.first_name}</td>
            <td className="py-1 pr-4">{e.student.email}</td>
            <td className="py-1 pr-4">{e.track ?? "—"}</td>
            <td className="py-1">{e.groups.join(", ")}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
