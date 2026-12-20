import { useMutation } from "@tanstack/react-query";
import { useEffect, useId, useRef, useState } from "react";

import {
  useV1AssessmentsAssessorsList,
  v1AssessmentsCreate,
  v1AssessmentsPartialUpdate,
  v1AssessmentsPublishCreate,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { Assessment, AssessmentLevelEnum, GridVersion, Proof, Situation } from "../../lib/api/generated/model";
import { DEFAULT_AXES, expectedAxes, isRated, LEVEL_LABELS, LEVELS, NO_RATING, type Rating } from "../../lib/assessment";
import { contentOf } from "../../lib/grids";
import { errorPayload } from "../../lib/http";
import { apiErrorMessages } from "../../lib/situations";
import { GridRating } from "./GridRating";

type Line = { level: AssessmentLevelEnum | ""; comment: string; proofs: string[]; observations: Record<string, Rating> };
type AxisDraft = { text: string; outcomes: string[] };
type Regression = { code: "regression"; outcomes: string[]; detail: string };

const EMPTY_LINE: Line = { level: "", comment: "", proofs: [], observations: {} };

function asRating(r: { level?: string; observed?: boolean | null; value?: number | null }): Rating {
  return { level: (r.level ?? "") as Rating["level"], observed: r.observed ?? null, value: r.value ?? null };
}

function initialLines(situation: Situation, draft?: Assessment): Record<string, Line> {
  return Object.fromEntries(
    situation.outcomes.map((o) => {
      const line = draft?.outcomes.find((l) => l.outcome.uuid === o.uuid);
      const observations = Object.fromEntries((line?.observations ?? []).map((x) => [x.key, asRating(x)]));
      return [o.uuid, { level: line?.level ?? "", comment: line?.comment ?? "", proofs: [...(line?.proofs ?? [])], observations }];
    }),
  );
}

function initialCriteria(draft?: Assessment): Record<string, Rating> {
  return Object.fromEntries((draft?.criteria ?? []).map((c) => [c.criterion, asRating(c)]));
}

function rated(ratings: Record<string, Rating>, keys: readonly string[]) {
  return keys.filter((k) => ratings[k] && isRated(ratings[k])).map((k) => ({ key: k, ...(ratings[k] as Rating) }));
}

function toggle(list: readonly string[], value: string): string[] {
  return list.includes(value) ? list.filter((v) => v !== value) : [...list, value];
}

type Props = {
  situation: Situation;
  /** Version de la grille : celle du brouillon, ou la grille en vigueur de la SAÉ pour une nouvelle évaluation. */
  grid: GridVersion;
  student: string;
  /** Utilisateur connecté : toujours co-évaluateur de ce qu'il enregistre. */
  me: string;
  draft?: Assessment;
  proofs: readonly Proof[];
  onSaved: (assessment: Assessment) => void;
};

/** Évaluation d'un étudiant dans une SAÉ : AC visés, axes, critères formatifs ; brouillon puis publication. */
export function AssessmentForm({ situation, grid, student, me, draft, proofs, onSaved }: Props) {
  const id = useId();
  const colleagues = useV1AssessmentsAssessorsList({ student }, { query: { retry: false } });
  const [coAssessors, setCoAssessors] = useState<string[]>(
    () => draft?.assessors.map((a) => a.uuid).filter((u) => u !== me) ?? [],
  );
  const codeToUuid = new Map(situation.outcomes.map((o) => [o.code, o.uuid]));
  const [lines, setLines] = useState(() => initialLines(situation, draft));
  const [axes, setAxes] = useState<AxisDraft[]>(
    () => draft?.axes.map((a) => ({ text: a.text, outcomes: a.outcomes.map((c) => codeToUuid.get(c) ?? c) })) ?? [],
  );
  const [criteria, setCriteria] = useState(() => initialCriteria(draft));
  const [comment, setComment] = useState(draft?.comment ?? "");
  const [uuid, setUuid] = useState(draft?.uuid);
  const [status, setStatus] = useState("");
  const [regression, setRegression] = useState<Regression | null>(null);
  const [confirming, setConfirming] = useState(false);
  const confirmButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (confirming) confirmButton.current?.focus();
  }, [confirming]);

  const content = contentOf(grid.content);
  const observablesOf = (code: string) => content.observables.find((g) => g.outcome === code)?.criteria ?? [];
  const lineOf = (outcome: string): Line => lines[outcome] ?? EMPTY_LINE;
  const evaluated = situation.outcomes.filter((o) => lineOf(o.uuid).level !== "");
  const payload = () => ({
    assessors: [me, ...coAssessors],
    comment,
    outcomes: evaluated.map((o) => ({
      outcome: o.uuid,
      level: lineOf(o.uuid).level as AssessmentLevelEnum,
      comment: lineOf(o.uuid).comment,
      proofs: lineOf(o.uuid).proofs,
      observations: rated(
        lineOf(o.uuid).observations,
        observablesOf(o.code).map((c) => c.key),
      ),
    })),
    criteria: rated(
      criteria,
      content.criteria.map((c) => c.key),
    ).map(({ key, ...rating }) => ({ criterion: key, ...rating })),
    axes: axes
      .filter((a) => a.text.trim() !== "")
      .map((a) => ({ text: a.text, outcomes: a.outcomes.filter((o) => lineOf(o).level) })),
  });

  const save = async (): Promise<Assessment> => {
    const saved = uuid
      ? await v1AssessmentsPartialUpdate(uuid, payload())
      : await v1AssessmentsCreate({ student, situation: situation.uuid, grid_version: grid.uuid, ...payload() });
    setUuid(saved.uuid);
    return saved;
  };

  const saveDraft = useMutation({
    mutationFn: save,
    onSuccess: (saved) => {
      setStatus("Brouillon enregistré.");
      onSaved(saved);
    },
  });
  const publish = useMutation({
    mutationFn: async (confirm: boolean) => {
      const saved = await save();
      return v1AssessmentsPublishCreate(saved.uuid, { confirm_regression: confirm });
    },
    onSuccess: (published) => {
      setRegression(null);
      setStatus("Évaluation publiée.");
      onSaved(published);
    },
    onError: (error) => {
      const data = errorPayload<Partial<Regression>>(error);
      setRegression(data?.code === "regression" ? (data as Regression) : null);
    },
  });
  const changed = () => {
    setStatus("");
    setConfirming(false);
  };
  const pending = saveDraft.isPending || publish.isPending;
  const error = publish.isError && !regression ? publish.error : saveDraft.isError ? saveDraft.error : null;

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        saveDraft.mutate();
      }}
      className="space-y-6"
    >
      <fieldset className="space-y-4">
        <legend className="text-lg font-semibold">Apprentissages critiques visés</legend>
        {situation.outcomes.length === 0 && <p className="text-slate-600">Cette situation ne vise aucun AC.</p>}
        {situation.outcomes.map((o) => {
          const line = lineOf(o.uuid);
          const count = axes.filter((a) => a.text.trim() && a.outcomes.includes(o.uuid)).length;
          const [low, high] = line.level ? DEFAULT_AXES[line.level] : [0, 0];
          const set = (patch: Partial<Line>) => {
            setLines({ ...lines, [o.uuid]: { ...line, ...patch } });
            changed();
          };
          return (
            <div key={o.uuid} className="space-y-2 rounded border border-slate-200 p-3">
              <p>
                <span className="font-semibold">{o.code}</span> {o.text}
              </p>
              <div role="radiogroup" aria-label={`Niveau ${o.code}`} className="flex flex-wrap gap-3">
                {LEVELS.map((level) => (
                  <label key={level} className="flex items-center gap-1">
                    <input type="radio" name={`${id}-${o.uuid}`} checked={line.level === level} onChange={() => set({ level })} />
                    {LEVEL_LABELS[level]}
                  </label>
                ))}
                <label className="flex items-center gap-1 text-slate-600">
                  <input type="radio" name={`${id}-${o.uuid}`} checked={line.level === ""} onChange={() => set({ level: "" })} />
                  Non évalué
                </label>
              </div>
              {line.level && (
                <p className={count < low || count > high ? "text-sm text-amber-900" : "text-sm text-slate-600"}>
                  Axes attendus : {expectedAxes(line.level)} · saisis : {count}
                  {line.level === "exceeded" && " · commentaire obligatoire"}
                </p>
              )}
              {observablesOf(o.code).length > 0 && (
                <fieldset className="space-y-2 border-l-2 border-vernis pl-3">
                  <legend className="text-sm font-medium">Critères observables de {o.code}</legend>
                  <p className="text-xs text-slate-600">Ils éclairent le niveau de l'AC, sans le calculer.</p>
                  {observablesOf(o.code).map((c) => (
                    <div key={c.key} className="space-y-1">
                      <p className="text-sm">{c.label}</p>
                      <GridRating
                        definition={c}
                        name={`${o.code} : ${c.label}`}
                        value={line.observations[c.key] ?? NO_RATING}
                        onChange={(rating) => set({ observations: { ...line.observations, [c.key]: rating } })}
                      />
                    </div>
                  ))}
                  {line.level === "" && Object.values(line.observations).some(isRated) && (
                    <p className="text-sm text-niveau-encours">Choisissez le niveau de {o.code} pour enregistrer ses observables.</p>
                  )}
                </fieldset>
              )}
              <label className="flex flex-col">
                <span className="text-sm">Commentaire {o.code}</span>
                <textarea rows={2} className="rounded border border-slate-300 px-2 py-1" value={line.comment} onChange={(e) => set({ comment: e.target.value })} />
              </label>
              {proofs.length > 0 && (
                <fieldset className="text-sm">
                  <legend>Preuves appuyant l'évaluation de {o.code}</legend>
                  {proofs.map((p) => (
                    <label key={p.uuid} className="mr-4 inline-flex items-center gap-1">
                      <input type="checkbox" checked={line.proofs.includes(p.uuid)} onChange={() => set({ proofs: toggle(line.proofs, p.uuid) })} />
                      {p.title} ({p.competence.short_name})
                    </label>
                  ))}
                </fieldset>
              )}
            </div>
          );
        })}
      </fieldset>

      <fieldset className="space-y-3">
        <legend className="text-lg font-semibold">Axes d'amélioration</legend>
        <p className="text-sm text-slate-600">Un axe peut porter sur plusieurs AC : il compte pour chacun.</p>
        {axes.map((axis, index) => (
          <div key={index} className="space-y-1 rounded border border-slate-200 p-3">
            <label className="flex flex-col">
              <span className="text-sm">Axe {index + 1}</span>
              <input
                className="rounded border border-slate-300 px-2 py-1"
                value={axis.text}
                onChange={(e) => {
                  setAxes(axes.map((a, i) => (i === index ? { ...a, text: e.target.value } : a)));
                  changed();
                }}
              />
            </label>
            <div className="flex flex-wrap gap-3 text-sm">
              {evaluated.map((o) => (
                <label key={o.uuid} className="flex items-center gap-1">
                  <input
                    type="checkbox"
                    checked={axis.outcomes.includes(o.uuid)}
                    onChange={() => {
                      setAxes(axes.map((a, i) => (i === index ? { ...a, outcomes: toggle(a.outcomes, o.uuid) } : a)));
                      changed();
                    }}
                  />
                  {o.code}
                </label>
              ))}
              <button
                type="button"
                className="text-red-800 underline"
                onClick={() => {
                  setAxes(axes.filter((_, i) => i !== index));
                  changed();
                }}
              >
                Retirer l'axe {index + 1}
              </button>
            </div>
          </div>
        ))}
        <button type="button" className="rounded border border-jalonia-700 px-3 py-1" onClick={() => setAxes([...axes, { text: "", outcomes: [] }])}>
          Ajouter un axe
        </button>
      </fieldset>

      {content.criteria.length > 0 && (
        <fieldset className="space-y-3">
          <legend className="text-lg font-semibold">Critères de la grille (formatif)</legend>
          <p className="text-sm text-slate-600">
            Grille « {grid.grid_title} », version {grid.number}. L'évaluation garde cette version, même si la grille évolue.
          </p>
          {content.criteria.map((c) => (
            <div key={c.key} className="space-y-1 rounded border border-slate-200 p-3">
              <p>
                <span className="font-semibold">{c.label}</span>
                {c.block === "specific" && <span className="ml-2 text-xs text-slate-600">propre à la SAÉ</span>}
                {c.question && <span className="block text-sm text-slate-600">{c.question}</span>}
              </p>
              <GridRating
                definition={c}
                name={c.label}
                value={criteria[c.key] ?? NO_RATING}
                onChange={(rating) => {
                  setCriteria({ ...criteria, [c.key]: rating });
                  changed();
                }}
              />
            </div>
          ))}
        </fieldset>
      )}

      <fieldset className="space-y-2">
        <legend className="text-lg font-semibold">Co-évaluateurs</legend>
        <p className="text-sm text-slate-600">
          L'évaluation est commune : chaque co-évaluateur peut la compléter. Seul un responsable de la situation ou de la
          compétence la publie.
        </p>
        {(colleagues.data ?? []).filter((c) => c.uuid !== me).length === 0 ? (
          <p className="text-sm text-slate-600">Aucun autre personnel du département.</p>
        ) : (
          <div className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
            {(colleagues.data ?? [])
              .filter((c) => c.uuid !== me)
              .map((c) => (
                <label key={c.uuid} className="flex items-center gap-1">
                  <input
                    type="checkbox"
                    checked={coAssessors.includes(c.uuid)}
                    onChange={() => {
                      setCoAssessors(toggle(coAssessors, c.uuid));
                      changed();
                    }}
                  />
                  {c.first_name} {c.last_name}
                </label>
              ))}
          </div>
        )}
      </fieldset>

      <label className="flex flex-col">
        <span className="text-lg font-semibold">Commentaire général</span>
        <textarea
          rows={3}
          className="rounded border border-slate-300 px-2 py-1"
          value={comment}
          onChange={(e) => {
            setComment(e.target.value);
            changed();
          }}
        />
      </label>

      {error && (
        <ul role="alert" className="list-inside list-disc text-red-800">
          {apiErrorMessages(error).map((m) => (
            <li key={m}>{m}</li>
          ))}
        </ul>
      )}
      {regression && (
        <div role="alert" className="space-y-2 rounded border border-red-700 bg-red-50 p-3">
          <p>
            {regression.detail} ({regression.outcomes.join(", ")})
          </p>
          <button type="button" disabled={pending} className="rounded bg-red-700 px-3 py-1.5 text-white" onClick={() => publish.mutate(true)}>
            Confirmer la régression et publier
          </button>
        </div>
      )}
      {status && <p role="status">{status}</p>}
      {confirming && (
        <div role="alertdialog" aria-labelledby={`${id}-confirmer`} className="space-y-2 rounded border border-jalonia-700 bg-jalonia-50 p-3">
          <p id={`${id}-confirmer`}>Publier définitivement ? L'étudiant verra l'évaluation, qui ne se modifiera plus.</p>
          <div className="flex flex-wrap gap-3">
            <button
              ref={confirmButton}
              type="button"
              disabled={pending}
              className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50"
              onClick={() => {
                setConfirming(false);
                publish.mutate(false);
              }}
            >
              Confirmer la publication
            </button>
            <button type="button" className="rounded border border-slate-400 px-3 py-1.5" onClick={() => setConfirming(false)}>
              Annuler
            </button>
          </div>
        </div>
      )}
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={pending} className="rounded border border-jalonia-700 px-3 py-1.5 disabled:opacity-50">
          Enregistrer le brouillon
        </button>
        <button
          type="button"
          disabled={pending || confirming}
          className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50"
          onClick={() => {
            setStatus("");
            setRegression(null);
            setConfirming(true);
          }}
        >
          Publier l'évaluation
        </button>
      </div>
      <p className="text-sm text-slate-600">Une évaluation publiée est définitive : l'étudiant la voit, elle ne se modifie plus.</p>
    </form>
  );
}
