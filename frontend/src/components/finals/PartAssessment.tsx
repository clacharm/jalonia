import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import { v1FinalsAssessCreate, v1FinalsPublishAssessmentCreate } from "../../lib/api/generated/endpoints/v1/v1";
import type { AssessmentLevelEnum, FinalAssessment, FinalPart, FinalPortfolio, JuryGradeSetting } from "../../lib/api/generated/model";
import { LEVEL_LABELS, expectedAxes } from "../../lib/assessment";
import { CRITERIA, formatDeadline } from "../../lib/finals";
import { apiErrorMessages } from "../../lib/situations";
import { BUTTON_PRIMARY, BUTTON_SECONDARY, INPUT } from "../../lib/ui";

const DECISIONS: Record<string, string> = { A: "A (acquis)", NA: "NA (non acquis)" };
const LEVELS = Object.keys(LEVEL_LABELS) as AssessmentLevelEnum[];

function frNumber(value: number): string {
  return value.toLocaleString("fr-FR", { maximumFractionDigits: 2 });
}

function gradeText(grade: number, rule: JuryGradeSetting | null): string {
  if (!rule) return frNumber(grade);
  return `${frNumber(grade)}/${rule.scale ?? 20} (coefficient ${frNumber(rule.coefficient ?? 1)})`;
}

function Warning({ text }: { text: string }) {
  if (!text) return null;
  return (
    <p role="note" className="rounded border border-amber-400 bg-amber-50 px-2 py-1 text-sm text-amber-900">
      {text}
    </p>
  );
}

/** L'évaluation publiée, telle que l'étudiant la lit. */
function Published({ assessment, rule }: { assessment: FinalAssessment; rule: JuryGradeSetting | null }) {
  return (
    <div className="space-y-2">
      {assessment.decision && (
        <p>
          Décision : <strong>{DECISIONS[assessment.decision as string]}</strong>
        </p>
      )}
      {assessment.grade != null && (
        <p>
          Note : <strong>{gradeText(assessment.grade, rule)}</strong>
        </p>
      )}
      <Warning text={assessment.warning} />
      <dl className="space-y-1 text-sm">
        {CRITERIA.map((c) => {
          const rating = assessment.criteria.find((r) => r.criterion === c.key);
          if (!rating) return null;
          return (
            <div key={c.key}>
              <dt className="font-medium">
                {c.label} : {LEVEL_LABELS[rating.level as AssessmentLevelEnum]}
              </dt>
              {(rating.axes as string[]).length > 0 && (
                <dd>
                  <ul className="list-disc pl-5">
                    {(rating.axes as string[]).map((a, i) => (
                      <li key={i}>{a}</li>
                    ))}
                  </ul>
                </dd>
              )}
            </div>
          );
        })}
      </dl>
      <p className="whitespace-pre-line">{assessment.text}</p>
      {assessment.published_at && (
        <p className="text-sm text-slate-600">
          Publiée le {formatDeadline(assessment.published_at)}
          {assessment.published_by && ` par ${assessment.published_by.first_name} ${assessment.published_by.last_name}`}.
        </p>
      )}
    </div>
  );
}

type Rating = { level: AssessmentLevelEnum | ""; axes: string };

/** Brouillon commun du jury : niveau et axes par critère, décision (semestre pair), texte ; puis publication. */
function AssessmentForm({ final, part, assessment }: { final: FinalPortfolio; part: FinalPart; assessment: FinalAssessment | null }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [ratings, setRatings] = useState<Record<string, Rating>>(() =>
    Object.fromEntries(
      CRITERIA.map((c) => {
        const saved = assessment?.criteria.find((r) => r.criterion === c.key);
        return [c.key, { level: (saved?.level as AssessmentLevelEnum) ?? "", axes: ((saved?.axes as string[]) ?? []).join("\n") }];
      }),
    ),
  );
  const [decision, setDecision] = useState<string>((assessment?.decision as string) ?? "");
  const [text, setText] = useState(assessment?.text ?? "");
  const rule = final.grade_rule;
  const [grade, setGrade] = useState(assessment?.grade == null ? "" : String(assessment.grade));
  const [confirming, setConfirming] = useState(false);
  const payload = () => ({
    part: part.id,
    criteria: CRITERIA.filter((c) => ratings[c.key]!.level).map((c) => ({
      criterion: c.key,
      level: ratings[c.key]!.level as AssessmentLevelEnum,
      axes: ratings[c.key]!.axes.split("\n").filter((a) => a.trim()),
    })),
    ...(final.decides && { decision: decision as "A" | "NA" | "" }),
    ...(rule && { grade: grade.trim() === "" ? null : Number(grade.replace(",", ".")) }),
    text,
  });
  const save = useMutation({ mutationFn: () => v1FinalsAssessCreate(final.uuid, payload()), onSuccess: () => queryClient.invalidateQueries() });
  const publish = useMutation({
    mutationFn: async () => {
      await v1FinalsAssessCreate(final.uuid, payload());
      return v1FinalsPublishAssessmentCreate(final.uuid, { part: part.id });
    },
    onSettled: () => queryClient.invalidateQueries(),
  });
  const set = (key: string, change: Partial<Rating>) => setRatings((r) => ({ ...r, [key]: { ...r[key]!, ...change } }));
  const error = save.error ?? publish.error;

  return (
    <form
      aria-label={`Évaluer : ${part.competence.short_name}`}
      className="space-y-3"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      {CRITERIA.map((c) => {
        const rating = ratings[c.key]!;
        return (
          <fieldset key={c.key} className="space-y-1">
            <legend className="font-medium">{c.label}</legend>
            <div className="flex flex-wrap items-start gap-3">
              <label className="flex flex-col text-sm" htmlFor={`${id}-${c.key}-niveau`}>
                Niveau
                <select
                  id={`${id}-${c.key}-niveau`}
                  className={INPUT}
                  value={rating.level}
                  onChange={(e) => set(c.key, { level: e.target.value as AssessmentLevelEnum | "" })}
                >
                  <option value="">Non évalué</option>
                  {LEVELS.map((l) => (
                    <option key={l} value={l}>
                      {LEVEL_LABELS[l]}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex grow flex-col text-sm" htmlFor={`${id}-${c.key}-axes`}>
                Axes d'amélioration, un par ligne{rating.level && ` (${expectedAxes(rating.level)} attendu(s))`}
                <textarea id={`${id}-${c.key}-axes`} rows={2} className={INPUT} value={rating.axes} onChange={(e) => set(c.key, { axes: e.target.value })} />
              </label>
            </div>
          </fieldset>
        );
      })}
      {final.decides ? (
        <fieldset className="space-y-1">
          <legend className="font-medium">Décision</legend>
          <div className="flex gap-4">
            {Object.entries(DECISIONS).map(([key, label]) => (
              <label key={key} className="flex items-center gap-1.5">
                <input type="radio" name={`${id}-decision`} checked={decision === key} onChange={() => setDecision(key)} />
                {label}
              </label>
            ))}
          </div>
        </fieldset>
      ) : (
        <p className="text-sm text-slate-600">Semestre impair : appropriation de la démarche, sans décision A / NA.</p>
      )}
      {rule && (
        <label className="flex w-40 flex-col text-sm" htmlFor={`${id}-note`}>
          Note sur {rule.scale ?? 20}
          <input
            id={`${id}-note`}
            type="number"
            min={0}
            max={rule.scale ?? 20}
            step="0.25"
            className={INPUT}
            value={grade}
            onChange={(e) => setGrade(e.target.value)}
          />
        </label>
      )}
      {assessment && <Warning text={assessment.warning} />}
      <label className="flex flex-col text-sm" htmlFor={`${id}-texte`}>
        Texte du jury (appréciation, conseil)
        <textarea id={`${id}-texte`} rows={4} className={INPUT} value={text} onChange={(e) => setText(e.target.value)} />
      </label>
      {error && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(error).join(" ")}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <button type="submit" className={BUTTON_SECONDARY} disabled={save.isPending}>
          Enregistrer le brouillon
        </button>
        {save.isSuccess && !save.isPending && (
          <span role="status" className="text-sm text-vernis">
            Brouillon enregistré.
          </span>
        )}
        {confirming ? (
          <>
            <span className="text-sm">Une fois publiée, l'évaluation ne se modifie plus et l'étudiant la voit.</span>
            <button type="button" className={BUTTON_PRIMARY} disabled={publish.isPending} onClick={() => publish.mutate()}>
              Confirmer la publication
            </button>
            <button type="button" className={BUTTON_SECONDARY} onClick={() => setConfirming(false)}>
              Annuler
            </button>
          </>
        ) : (
          <button type="button" className={BUTTON_PRIMARY} onClick={() => setConfirming(true)}>
            Publier
          </button>
        )}
      </div>
    </form>
  );
}

/** Évaluation du jury sous une compétence : formulaire pour le jury, évaluation publiée pour les autres. */
export function PartAssessment({ final, part }: { final: FinalPortfolio; part: FinalPart }) {
  const assessment = part.assessment;
  const published = Boolean(assessment?.published_at);
  if (!published && !final.can_assess) return null;
  return (
    <section aria-label={`Évaluation du jury, ${part.competence.short_name}`} className="space-y-2 rounded-md border border-vernis bg-vernis-soft p-4">
      <h4 className="font-semibold">Évaluation du jury{!published && " (brouillon commun du jury)"}</h4>
      {published && assessment ? <Published assessment={assessment} rule={final.grade_rule} /> : <AssessmentForm final={final} part={part} assessment={assessment} />}
    </section>
  );
}
