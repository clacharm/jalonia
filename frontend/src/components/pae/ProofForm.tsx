import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import { getV1ProofsRetrieveQueryKey, useV1TracesList, v1ProofsPartialUpdate } from "../../lib/api/generated/endpoints/v1/v1";
import type { PortfolioDetail, Proof, ProofAnalysis } from "../../lib/api/generated/model";
import { move, PROVE_QUESTIONS, toggle } from "../../lib/pae";
import { apiErrorMessages } from "../../lib/situations";

/** Titre, traces, AC, CE cités et analyse « prouver » d'une preuve. Lecture seule sans droit de modifier. */
export function ProofForm({ proof, portfolio }: { proof: Proof; portfolio: PortfolioDetail }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [title, setTitle] = useState(proof.title);
  const [traces, setTraces] = useState<string[]>(proof.traces.map((t) => t.uuid));
  const library = useV1TracesList({ student: proof.student.uuid }, { query: { enabled: proof.can_edit } });
  const [outcomes, setOutcomes] = useState<string[]>(proof.outcomes.map((o) => o.uuid));
  const [components, setComponents] = useState<number[]>(proof.components.map((c) => c.id));
  const [analysis, setAnalysis] = useState<ProofAnalysis>({ ...proof.analysis });
  const [saved, setSaved] = useState(false);

  const save = useMutation({
    mutationFn: () => v1ProofsPartialUpdate(proof.uuid, { title, traces, outcomes, components, analysis }),
    onSuccess: (updated) => {
      queryClient.setQueryData(getV1ProofsRetrieveQueryKey(proof.uuid), updated);
      void queryClient.invalidateQueries(); // compteurs du PAÉ, listes de preuves
      setAnalysis({ ...updated.analysis }); // valeurs nettoyées par le serveur
      setTitle(updated.title);
      setSaved(true);
    },
  });
  const changed = () => setSaved(false);
  const edit = (next: string[]) => {
    setTraces(next);
    changed();
  };
  const known = new Map<string, { title: string; situation: string }>();
  for (const t of [...proof.traces, ...(library.data?.results ?? [])]) known.set(t.uuid, { title: t.title, situation: t.situation.title });

  if (!proof.can_edit) {
    return (
      <div className="space-y-4">
        <section aria-labelledby={`${id}-ac`}>
          <h2 id={`${id}-ac`} className="text-lg font-semibold">
            Apprentissages critiques
          </h2>
          <ul className="list-inside list-disc">
            {proof.outcomes.map((o) => (
              <li key={o.uuid}>
                {o.code} — {o.text}
              </li>
            ))}
          </ul>
          {proof.outcomes.length === 0 && <p className="text-slate-600">Aucun AC rattaché.</p>}
        </section>
        {proof.components.length > 0 && (
          <p>
            <span className="font-semibold">CE cités : </span>
            {proof.components.map((c) => c.code).join(", ")}
          </p>
        )}
        <dl className="space-y-2">
          {PROVE_QUESTIONS.map((q) => (
            <div key={q.key}>
              <dt className="font-semibold">{q.label}</dt>
              <dd className="whitespace-pre-line">{proof.analysis[q.key] || "—"}</dd>
            </div>
          ))}
        </dl>
      </div>
    );
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
      className="space-y-4"
    >
      <div className="flex flex-col">
        <label htmlFor={`${id}-nom`} className="text-lg font-semibold">
          Titre de la preuve
        </label>
        <input
          id={`${id}-nom`}
          className="rounded border border-slate-300 px-2 py-1"
          maxLength={200}
          required
          value={title}
          onChange={(e) => {
            setTitle(e.target.value);
            changed();
          }}
        />
      </div>

      <fieldset className="space-y-2">
        <legend className="text-lg font-semibold">Traces de la preuve</legend>
        <ol className="space-y-1">
          {traces.map((uuid, i) => {
            const name = known.get(uuid)?.title ?? "Trace";
            const situation = known.get(uuid)?.situation;
            return (
              <li key={uuid} className="flex flex-wrap items-baseline gap-2 border-l-2 border-vernis-soft pl-3">
                <span className="tabular-nums text-slate-600">{i + 1}.</span>
                <span className="font-medium">{name}</span>
                {situation && <span className="text-sm text-slate-600">{situation}</span>}
                <span className="ml-auto flex gap-1 text-sm">
                  <button type="button" className="rounded border border-trait px-1.5 disabled:opacity-40" disabled={i === 0} aria-label={`Monter « ${name} »`} onClick={() => edit(move(traces, i, -1))}>
                    ↑
                  </button>
                  <button
                    type="button"
                    className="rounded border border-trait px-1.5 disabled:opacity-40"
                    disabled={i === traces.length - 1}
                    aria-label={`Descendre « ${name} »`}
                    onClick={() => edit(move(traces, i, 1))}
                  >
                    ↓
                  </button>
                  <button
                    type="button"
                    className="rounded border border-trait px-1.5 disabled:opacity-40"
                    disabled={traces.length === 1}
                    aria-label={`Retirer « ${name} » de la preuve`}
                    onClick={() => edit(traces.filter((t) => t !== uuid))}
                  >
                    Retirer
                  </button>
                </span>
              </li>
            );
          })}
        </ol>
        <div className="flex flex-col">
          <label htmlFor={`${id}-ajout`} className="text-sm font-semibold">
            Ajouter une trace de ma bibliothèque
          </label>
          <select
            id={`${id}-ajout`}
            className="rounded border border-slate-300 px-2 py-1"
            value=""
            onChange={(e) => {
              if (e.target.value) edit([...traces, e.target.value]);
            }}
          >
            <option value="">— Choisir une trace —</option>
            {(library.data?.results ?? [])
              .filter((t) => !traces.includes(t.uuid))
              .map((t) => (
                <option key={t.uuid} value={t.uuid}>
                  {t.title} ({t.situation.title})
                </option>
              ))}
          </select>
        </div>
      </fieldset>

      <fieldset className="space-y-1">
        <legend className="text-lg font-semibold">Quels AC cette preuve démontre-t-elle ?</legend>
        {portfolio.outcomes.map((o) => (
          <label key={o.uuid} className="flex items-start gap-2">
            <input
              type="checkbox"
              className="mt-1"
              checked={outcomes.includes(o.uuid)}
              onChange={() => {
                setOutcomes(toggle(outcomes, o.uuid));
                changed();
              }}
            />
            <span>
              <span className="font-semibold">{o.code}</span> {o.text}
              {o.level > 1 && <span className="text-sm text-slate-600"> (niveau {o.level})</span>}
            </span>
          </label>
        ))}
      </fieldset>

      {portfolio.components.length > 0 && (
        <fieldset className="space-y-1">
          <legend className="text-lg font-semibold">Composantes essentielles citées</legend>
          {portfolio.components.map((c) => (
            <label key={c.id} className="flex items-start gap-2">
              <input
                type="checkbox"
                className="mt-1"
                checked={components.includes(c.id)}
                onChange={() => {
                  setComponents(toggle(components, c.id));
                  changed();
                }}
              />
              <span>
                <span className="font-semibold">{c.code}</span> {c.text}
              </span>
            </label>
          ))}
        </fieldset>
      )}

      <fieldset className="space-y-3">
        <legend className="text-lg font-semibold">Prouver</legend>
        {PROVE_QUESTIONS.map((q) => (
          <div key={q.key} className="flex flex-col">
            <label htmlFor={`${id}-${q.key}`} className="font-semibold">
              {q.label}
            </label>
            <p id={`${id}-${q.key}-aide`} className="text-sm text-slate-600">
              {q.hint}
            </p>
            <textarea
              id={`${id}-${q.key}`}
              aria-describedby={`${id}-${q.key}-aide`}
              rows={3}
              className="rounded border border-slate-300 px-2 py-1"
              value={analysis[q.key] ?? ""}
              onChange={(e) => {
                setAnalysis({ ...analysis, [q.key]: e.target.value });
                changed();
              }}
            />
          </div>
        ))}
      </fieldset>

      {save.isError && (
        <ul role="alert" className="list-inside list-disc text-red-800">
          {apiErrorMessages(save.error).map((m) => (
            <li key={m}>{m}</li>
          ))}
        </ul>
      )}
      {saved && <p role="status">Preuve enregistrée.</p>}
      <button type="submit" disabled={save.isPending} className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50">
        Enregistrer la preuve
      </button>
    </form>
  );
}
