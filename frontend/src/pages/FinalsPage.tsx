import { NewRequest } from "../components/finals/NewRequest";
import { FinalDocument } from "../components/finals/FinalDocument";
import { JuryGradeSettings } from "../components/finals/JuryGradeSettings";
import { MyJuries } from "../components/finals/MyJuries";
import { RequestRoster } from "../components/finals/RequestRoster";
import { useMe } from "../hooks/useMe";
import { usePageTitle } from "../hooks/usePageTitle";
import { useV1FinalRequestsList, useV1FinalsList } from "../lib/api/generated/endpoints/v1/v1";

function StudentFinals() {
  const finals = useV1FinalsList();
  if (finals.isError) return <p role="alert">Impossible de charger votre PAÉ final.</p>;
  if (!finals.data) return <p role="status">Chargement…</p>;
  if (finals.data.length === 0) return <p>Aucun PAÉ final ne vous est demandé pour l'instant.</p>;
  return (
    <div className="space-y-6">
      {finals.data.map((f) => (
        <FinalDocument key={f.uuid} final={f} />
      ))}
    </div>
  );
}

function StaffFinals({ directorOf, me }: { directorOf: string[]; me: string }) {
  const director = directorOf.length > 0;
  const requests = useV1FinalRequestsList();
  return (
    <div className="space-y-6">
      <MyJuries me={me} />
      {requests.isError && <p role="alert">Impossible de charger les demandes.</p>}
      {requests.data?.length === 0 && (
        <p>{director ? "Aucune demande pour l'instant : choisissez un semestre ci-dessous." : "Aucun PAÉ final n'est demandé pour l'instant."}</p>
      )}
      {requests.data?.map((r) => (
        <RequestRoster key={r.uuid} request={r} />
      ))}
      {director && <NewRequest />}
      {directorOf.map((code) => (
        <JuryGradeSettings key={code} code={code} />
      ))}
    </div>
  );
}

/** PAÉ final : l'étudiant rédige et remet le sien ; l'équipe suit les remises et débloque les retards. */
export default function FinalsPage() {
  const { me, directorOf } = useMe();
  const student = Boolean(me?.is_student);
  usePageTitle(student ? "Mon PAÉ final" : "PAÉ finaux");
  if (!me) return <p role="status">Chargement…</p>;
  return (
    <section aria-labelledby="titre-pae-final" className="space-y-4">
      <h1 id="titre-pae-final" className="font-display text-2xl font-bold">
        {student ? "Mon PAÉ final" : "PAÉ finaux"}
      </h1>
      <p className="max-w-prose text-slate-700">
        {student
          ? "Un document global, avec une partie par compétence demandée. Rédigez chaque partie, puis remettez votre PAÉ final avant l'échéance."
          : "Le directeur des études demande le PAÉ final d'un semestre et constitue les jurys. Vous suivez les remises, et vous pouvez débloquer un étudiant en retard ; membre d'un jury, vous lisez les PAÉ finaux qui lui sont affectés."}
      </p>
      {student ? <StudentFinals /> : <StaffFinals directorOf={directorOf} me={me.uuid} />}
    </section>
  );
}
