import { Fragment, useState } from "react";
import { Link } from "react-router";

import { useV1FinalRequestsRosterList, v1FinalRequestsUnlockCreate } from "../../lib/api/generated/endpoints/v1/v1";
import type { FinalRequest } from "../../lib/api/generated/model";
import { STATE_LABELS, TEMPLATES_LABELS, formatDeadline } from "../../lib/finals";
import { EditRequest } from "./EditRequest";
import { RequestJuries } from "./RequestJuries";
import { UnlockForm } from "./UnlockForm";

/** Une demande de PAÉ final, et où en sont les étudiants que le lecteur suit. */
export function RequestRoster({ request }: { request: FinalRequest }) {
  const roster = useV1FinalRequestsRosterList(request.uuid);
  const [unlocking, setUnlocking] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const rows = roster.data ?? [];
  const late = rows.filter((r) => r.late).length;
  return (
    <article aria-labelledby={`demande-${request.uuid}`} className="space-y-3 rounded-lg border border-trait bg-white p-5">
      <header>
        <h2 id={`demande-${request.uuid}`} className="font-display text-xl font-bold">
          {request.title}, {request.semester_label}
        </h2>
        <p className="text-sm text-slate-700">
          Échéance le {formatDeadline(request.due_at)}. Compétences demandées :{" "}
          {request.competence_details.map((c) => `${c.number}. ${c.short_name}`).join(", ")}. {TEMPLATES_LABELS[request.templates ?? "guided"]}.
        </p>
        {request.instructions && <p className="whitespace-pre-line text-sm text-slate-700">Consignes : {request.instructions}</p>}
        {request.can_edit && !editing && (
          <button type="button" className="text-sm text-vernis underline" onClick={() => setEditing(true)} aria-label={`Modifier la demande ${request.title}`}>
            Modifier la demande
          </button>
        )}
      </header>
      {editing && <EditRequest request={request} onDone={() => setEditing(false)} />}
      {roster.isError && <p role="alert">Impossible de charger les étudiants.</p>}
      {roster.data && rows.length === 0 && <p className="text-sm text-slate-600">Vous ne suivez aucun étudiant de ce semestre.</p>}
      {rows.length > 0 && (
        <>
          <p className="text-sm">
            {rows.filter((r) => r.status === "submitted").length} remis sur {rows.length}
            {late > 0 && `, ${late} en retard`}.
          </p>
          <table className="w-full text-left text-sm">
            <thead className="border-b border-trait text-slate-600">
              <tr>
                <th className="py-1.5 font-medium">Étudiant</th>
                <th className="font-medium">État</th>
                <th className="font-medium">Échéance</th>
                <th className="font-medium">Jury</th>
                <th className="font-medium">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const name = `${r.student.first_name} ${r.student.last_name}`;
                return (
                  <Fragment key={r.student.uuid}>
                    <tr className="border-b border-trait/60">
                      <td className="py-1.5">
                        {r.final ? (
                          <Link to={`/pae-final/${r.final}`} className="text-vernis underline">
                            {name}
                          </Link>
                        ) : (
                          name
                        )}
                      </td>
                      <td>
                        {STATE_LABELS[r.status]}
                        {r.late && <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-amber-900">en retard</span>}
                      </td>
                      <td>{formatDeadline(r.deadline)}</td>
                      <td>{r.jury_name || <span className="text-slate-500">—</span>}</td>
                      <td className="text-right">
                        {r.can_unlock && unlocking !== r.student.uuid && (
                          <button type="button" aria-label={`Débloquer ${name}`} className="text-vernis underline" onClick={() => setUnlocking(r.student.uuid)}>
                            Débloquer
                          </button>
                        )}
                      </td>
                    </tr>
                    {unlocking === r.student.uuid && (
                      <tr>
                        <td colSpan={5} className="py-2">
                          <UnlockForm
                            name={name}
                            unlock={(until, comment) => v1FinalRequestsUnlockCreate(request.uuid, { student: r.student.uuid, until, comment })}
                            onDone={() => setUnlocking(null)}
                          />
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </>
      )}
      {request.can_edit && <RequestJuries request={request} roster={rows} />}
    </article>
  );
}
