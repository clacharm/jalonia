import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import { useV1FinalRequestsTargetsList, v1FinalRequestsPartialUpdate } from "../../lib/api/generated/endpoints/v1/v1";
import type { FinalRequest, TemplatesEnum } from "../../lib/api/generated/model";
import { TEMPLATES_LABELS, dayOf, endOfDay } from "../../lib/finals";
import { apiErrorMessages } from "../../lib/situations";
import { BUTTON_PRIMARY, BUTTON_SECONDARY, INPUT } from "../../lib/ui";

/**
 * Le directeur des études modifie une demande : titre, consignes, échéance, trame. Les compétences demandées
 * ne changent que tant qu'aucun étudiant n'a ouvert son PAÉ final.
 */
export function EditRequest({ request, onDone }: { request: FinalRequest; onDone: () => void }) {
  const id = useId();
  const queryClient = useQueryClient();
  const targets = useV1FinalRequestsTargetsList({ query: { enabled: !request.started } });
  const [title, setTitle] = useState(request.title ?? "");
  const [instructions, setInstructions] = useState(request.instructions ?? "");
  const [day, setDay] = useState(dayOf(request.due_at));
  const [templates, setTemplates] = useState<TemplatesEnum>(request.templates ?? "guided");
  const [competences, setCompetences] = useState<string[]>(request.competence_details.map((c) => c.uuid));
  const save = useMutation({
    mutationFn: () =>
      v1FinalRequestsPartialUpdate(request.uuid, {
        title,
        instructions,
        templates,
        ...(day !== dayOf(request.due_at) && { due_at: endOfDay(day) }),
        ...(!request.started && { competences }),
      }),
    onSuccess: async () => {
      await queryClient.invalidateQueries();
      onDone();
    },
  });
  const available = targets.data?.find((t) => t.semester === request.semester)?.competences ?? [];
  const imposing = templates !== "choice" && templates !== request.templates && request.started;

  return (
    <form
      aria-label={`Modifier la demande ${request.title}`}
      className="space-y-3 rounded-md border border-trait bg-papier p-4"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <div className="flex flex-wrap gap-4">
        <label className="flex flex-col text-sm" htmlFor={`${id}-titre`}>
          Titre
          <input id={`${id}-titre`} required maxLength={120} className={INPUT} value={title} onChange={(e) => setTitle(e.target.value)} />
        </label>
        <label className="flex flex-col text-sm" htmlFor={`${id}-echeance`}>
          Échéance (23 h 59)
          <input id={`${id}-echeance`} type="date" required className={INPUT} value={day} onChange={(e) => setDay(e.target.value)} />
        </label>
        <label className="flex flex-col text-sm" htmlFor={`${id}-trames`}>
          Trame du document
          <select id={`${id}-trames`} className={INPUT} value={templates} onChange={(e) => setTemplates(e.target.value as TemplatesEnum)}>
            {(Object.keys(TEMPLATES_LABELS) as TemplatesEnum[]).map((t) => (
              <option key={t} value={t}>
                {TEMPLATES_LABELS[t]}
              </option>
            ))}
          </select>
        </label>
      </div>
      {imposing && (
        <p role="note" className="text-sm text-slate-700">
          Les PAÉ finaux en cours prendront cette trame, sans rien perdre ; ceux déjà remis gardent la leur.
        </p>
      )}
      <p className="text-sm text-slate-600">Les étudiants débloqués gardent leur échéance propre.</p>
      {request.started ? (
        <p className="text-sm text-slate-600">Des étudiants ont ouvert leur PAÉ final : les compétences demandées ne changent plus.</p>
      ) : (
        available.length > 0 && (
          <fieldset className="space-y-1">
            <legend className="text-sm font-semibold">
              Compétences demandées ({competences.length}/{available.length})
            </legend>
            <div className="flex flex-wrap gap-x-5 gap-y-1">
              {available.map((c) => (
                <label key={c.uuid} className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={competences.includes(c.uuid)}
                    onChange={(e) => setCompetences(e.target.checked ? [...competences, c.uuid] : competences.filter((x) => x !== c.uuid))}
                  />
                  {c.number}. {c.short_name}
                  {c.track && <span className="text-sm text-slate-600">({c.track})</span>}
                </label>
              ))}
            </div>
          </fieldset>
        )
      )}
      <label className="flex flex-col text-sm" htmlFor={`${id}-consignes`}>
        Consignes (facultatives)
        <textarea id={`${id}-consignes`} rows={3} className={INPUT} value={instructions} onChange={(e) => setInstructions(e.target.value)} />
      </label>
      {save.isError && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(save.error).join(" ")}
        </p>
      )}
      <div className="flex gap-2">
        <button type="submit" className={BUTTON_PRIMARY} disabled={!title.trim() || !day || competences.length === 0 || save.isPending}>
          Enregistrer la demande
        </button>
        <button type="button" className={BUTTON_SECONDARY} onClick={onDone}>
          Annuler
        </button>
      </div>
    </form>
  );
}
