import {
  useV1AssessmentsList,
  useV1GridVersionsInEffectRetrieve,
  useV1PositioningsList,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { Situation } from "../../lib/api/generated/model";
import { GridContentView } from "../grids/GridContentView";
import { AssessmentView } from "./AssessmentView";
import { PositioningPicker } from "./PositioningPicker";

/** Côté étudiant, sur la page d'une situation : positionnement sur les AC visés et évaluations publiées. */
export function MySituationAssessment({ situation, student }: { situation: Situation; student: string }) {
  const positionings = useV1PositioningsList({ situation: situation.uuid, student });
  const assessments = useV1AssessmentsList({ situation: situation.uuid, student });
  const grid = useV1GridVersionsInEffectRetrieve({ situation: situation.uuid }, { query: { retry: false } });
  // Liste triée du plus récent au plus ancien : la première valeur trouvée est la courante.
  const current = new Map<string, (typeof positionings.data & object)["results"][number]>();
  for (const p of positionings.data?.results ?? []) if (!current.has(p.outcome)) current.set(p.outcome, p);
  if (situation.outcomes.length === 0)
    return <p>Cette situation ne vise aucun apprentissage critique : il n'y a rien à évaluer ici.</p>;
  return (
    <section aria-labelledby="titre-mon-positionnement" className="space-y-3">
      <h2 id="titre-mon-positionnement" className="text-lg font-semibold">
        Mon positionnement dans cette situation
      </h2>
      <ul className="space-y-2">
        {situation.outcomes.map((o) => (
          <li key={o.uuid} className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-200 px-3 py-1">
            <span>
              <span className="font-semibold">{o.code}</span> {o.text}
            </span>
            <PositioningPicker outcome={o.uuid} code={o.code} situation={situation.uuid} value={current.get(o.uuid)?.value} />
          </li>
        ))}
      </ul>
      {grid.data && (
        <details className="rounded-md border border-trait bg-white">
          <summary className="cursor-pointer px-3 py-2 font-semibold">
            Grille d'évaluation de la SAÉ{" "}
            <span className="font-normal text-slate-600">
              (« {grid.data.grid_title} », version {grid.data.number})
            </span>
          </summary>
          <div className="border-t border-trait p-3">
            <GridContentView content={grid.data.content} />
          </div>
        </details>
      )}
      {(assessments.data?.results.length ?? 0) > 0 && (
        <>
          <h2 className="text-lg font-semibold">Mes évaluations</h2>
          {assessments.data?.results.map((a) => <AssessmentView key={a.uuid} assessment={a} />)}
        </>
      )}
    </section>
  );
}
