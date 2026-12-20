import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";
import { useNavigate } from "react-router";

import { useV1TracesList, v1ProofsCreate } from "../../lib/api/generated/endpoints/v1/v1";
import type { PortfolioOutcome } from "../../lib/api/generated/model";
import { move } from "../../lib/pae";
import { apiErrorMessages } from "../../lib/situations";

type Props = {
  portfolio: string;
  student: string;
  outcomes: readonly PortfolioOutcome[];
  /** Traces choisies, dans l'ordre de la preuve (cochées sous les AC ou ajoutées ici). */
  chosen: readonly string[];
  onChange: (chosen: string[]) => void;
};

/**
 * Composer une preuve : une ou plusieurs traces de sa bibliothèque (elles ne sont pas copiées),
 * éventuellement de plusieurs SAÉ, et un titre. Les AC et CE des traces sont repris ; on les ajuste ensuite.
 */
export function AddProof({ portfolio, student, outcomes, chosen, onChange }: Props) {
  const id = useId();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const library = useV1TracesList({ student });
  const [title, setTitle] = useState("");

  // Titre et SAÉ de chaque trace : la bibliothèque, à défaut les listes du PAÉ vivant.
  const known = new Map<string, { title: string; situation: string }>();
  for (const o of outcomes) for (const t of o.traces) known.set(t.uuid, { title: t.title, situation: t.situation });
  for (const t of library.data?.results ?? []) known.set(t.uuid, { title: t.title, situation: t.situation.title });
  const others = (library.data?.results ?? []).filter((t) => !chosen.includes(t.uuid));
  const first = chosen[0];
  const firstTitle = first === undefined ? undefined : known.get(first)?.title;

  const create = useMutation({
    mutationFn: () => v1ProofsCreate({ portfolio, traces: [...chosen], ...(title.trim() ? { title: title.trim() } : {}) }),
    onSuccess: (proof) => {
      onChange([]);
      void queryClient.invalidateQueries();
      void navigate(`/preuves/${proof.uuid}`);
    },
  });

  return (
    <form
      id="nouvelle-preuve"
      aria-labelledby={`${id}-titre`}
      onSubmit={(e) => {
        e.preventDefault();
        if (chosen.length > 0) create.mutate();
      }}
      className="space-y-3 rounded-md border border-trait bg-white p-4"
    >
      <h3 id={`${id}-titre`} className="font-semibold">
        Nouvelle preuve
      </h3>
      <p className="text-sm text-slate-700">
        Cochez des traces sous les AC, ou ajoutez-en de votre bibliothèque. Une preuve peut réunir des traces de plusieurs SAÉ.
      </p>

      {chosen.length === 0 ? (
        <p className="text-sm text-slate-600">Aucune trace choisie.</p>
      ) : (
        <ol className="space-y-1" aria-label="Traces de la nouvelle preuve">
          {chosen.map((uuid, i) => {
            const t = known.get(uuid);
            const name = t?.title ?? "Trace";
            return (
              <li key={uuid} className="flex flex-wrap items-baseline gap-2 border-l-2 border-vernis-soft pl-3">
                <span className="tabular-nums text-slate-600">{i + 1}.</span>
                <span className="font-medium">{name}</span>
                {t && <span className="text-sm text-slate-600">{t.situation}</span>}
                <span className="ml-auto flex gap-1 text-sm">
                  <button type="button" className="rounded border border-trait px-1.5 disabled:opacity-40" disabled={i === 0} aria-label={`Monter « ${name} »`} onClick={() => onChange(move(chosen, i, -1))}>
                    ↑
                  </button>
                  <button
                    type="button"
                    className="rounded border border-trait px-1.5 disabled:opacity-40"
                    disabled={i === chosen.length - 1}
                    aria-label={`Descendre « ${name} »`}
                    onClick={() => onChange(move(chosen, i, 1))}
                  >
                    ↓
                  </button>
                  <button type="button" className="rounded border border-trait px-1.5" aria-label={`Retirer « ${name} »`} onClick={() => onChange(chosen.filter((c) => c !== uuid))}>
                    Retirer
                  </button>
                </span>
              </li>
            );
          })}
        </ol>
      )}

      <div className="flex flex-wrap items-end gap-3">
        <div className="flex min-w-64 flex-1 flex-col">
          <label htmlFor={`${id}-ajout`} className="text-sm font-semibold">
            Ajouter une trace de ma bibliothèque
          </label>
          <select
            id={`${id}-ajout`}
            className="rounded border border-slate-300 px-2 py-1"
            value=""
            disabled={library.isError}
            onChange={(e) => {
              if (e.target.value) onChange([...chosen, e.target.value]);
            }}
          >
            <option value="">{library.isError ? "Bibliothèque indisponible" : "— Choisir une trace —"}</option>
            {others.map((t) => (
              <option key={t.uuid} value={t.uuid}>
                {t.title} ({t.situation.title})
              </option>
            ))}
          </select>
        </div>
        <div className="flex min-w-64 flex-1 flex-col">
          <label htmlFor={`${id}-nom`} className="text-sm font-semibold">
            Titre de la preuve
          </label>
          <input
            id={`${id}-nom`}
            className="rounded border border-slate-300 px-2 py-1"
            maxLength={200}
            value={title}
            placeholder={firstTitle ?? "Par défaut, celui de la première trace"}
            onChange={(e) => setTitle(e.target.value)}
          />
        </div>
      </div>

      <button type="submit" disabled={chosen.length === 0 || create.isPending} className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50">
        {chosen.length > 1 ? `Créer la preuve avec ces ${chosen.length} traces` : "Créer la preuve"}
      </button>
      {create.isError && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(create.error).join(" ")}
        </p>
      )}
    </form>
  );
}
