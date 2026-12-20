import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router";

import { AssessmentForm } from "../components/assessment/AssessmentForm";
import { AssessmentView } from "../components/assessment/AssessmentView";
import { useMe } from "../hooks/useMe";
import { usePageTitle } from "../hooks/usePageTitle";
import {
  useV1AssessmentsList,
  useV1AssessmentsRosterList,
  useV1GridVersionsInEffectRetrieve,
  useV1GridVersionsRetrieve,
  useV1ProofsList,
  useV1SituationsRetrieve,
} from "../lib/api/generated/endpoints/v1/v1";
import { ofName } from "../lib/assessment";

/** Évaluer un étudiant dans une situation : brouillon en cours, ou nouvelle évaluation ; historique publié. */
export default function AssessmentPage() {
  const { uuid = "", student = "" } = useParams();
  const queryClient = useQueryClient();
  const { me } = useMe();
  const situation = useV1SituationsRetrieve(uuid);
  const roster = useV1AssessmentsRosterList({ situation: uuid }, { query: { retry: false } });
  const assessments = useV1AssessmentsList({ situation: uuid, student });
  const proofs = useV1ProofsList({ situation: uuid });
  const [starting, setStarting] = useState(false);
  // Le brouillon garde sa version de grille ; une nouvelle évaluation prend la grille en vigueur de la SAÉ.
  const draftGrid = assessments.data?.results.find((a) => a.published_at === null && a.can_edit)?.grid_version?.uuid;
  const inEffect = useV1GridVersionsInEffectRetrieve({ situation: uuid }, { query: { retry: false } });
  const olderGrid = draftGrid !== undefined && inEffect.data !== undefined && draftGrid !== inEffect.data.uuid;
  const draftVersion = useV1GridVersionsRetrieve(draftGrid ?? "", { query: { enabled: olderGrid } });
  const grid = olderGrid ? draftVersion.data : inEffect.data;
  const person = roster.data?.find((r) => r.student.uuid === student)?.student;
  const name = person ? `${person.first_name} ${person.last_name}` : "l'étudiant";
  const title = `Évaluation ${ofName(name)}`;
  usePageTitle(title);

  if (situation.isError || roster.isError) {
    return <p role="alert">Vous ne pouvez pas évaluer dans cette situation.</p>;
  }
  const s = situation.data;
  const list = assessments.data?.results;
  if (inEffect.isError) return <p role="alert">La grille d'évaluation de cette situation est introuvable.</p>;
  if (!s || !list || !roster.data || !me || !grid) return <p role="status">Chargement…</p>;
  if (!person) return <p role="alert">Cet étudiant ne participe pas à cette situation.</p>;

  const draft = list.find((a) => a.published_at === null && a.can_edit);
  const published = list.filter((a) => a.published_at !== null);
  const studentProofs = (proofs.data?.results ?? []).filter((p) => p.student.uuid === student);
  const showForm = draft !== undefined || starting || list.length === 0;

  return (
    <article aria-labelledby="titre-evaluation" className="space-y-6">
      <p>
        <Link to={`/situations/${s.uuid}`} className="text-sm underline">
          ← {s.title}
        </Link>
      </p>
      <h1 id="titre-evaluation" className="text-2xl font-bold">
        {title}
      </h1>
      {showForm ? (
        <AssessmentForm
          key={student}
          situation={s}
          grid={grid}
          student={student}
          me={me.uuid}
          draft={draft}
          proofs={studentProofs}
          onSaved={(saved) => {
            if (saved.published_at) setStarting(false);
            void queryClient.invalidateQueries();
          }}
        />
      ) : (
        <button type="button" className="rounded bg-jalonia-700 px-3 py-1.5 text-white" onClick={() => setStarting(true)}>
          Nouvelle évaluation
        </button>
      )}
      {published.length > 0 && (
        <section aria-labelledby="titre-publiees" className="space-y-3">
          <h2 id="titre-publiees" className="text-lg font-semibold">
            Évaluations publiées
          </h2>
          {published.map((a) => (
            <AssessmentView key={a.uuid} assessment={a} />
          ))}
        </section>
      )}
    </article>
  );
}
