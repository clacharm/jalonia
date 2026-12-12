import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";
import { Link } from "react-router";

import {
  useV1JuriesList,
  v1JuriesAssignCreate,
  v1JuriesCreate,
  v1JuriesDestroy,
  v1JuriesMembersUpdate,
  v1JuriesUnassignCreate,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { FinalRequest, FinalRosterEntry, Jury } from "../../lib/api/generated/model";
import { STATE_LABELS } from "../../lib/finals";
import { apiErrorMessages } from "../../lib/situations";
import { BUTTON_PRIMARY, BUTTON_SECONDARY, INPUT } from "../../lib/ui";

const fullName = (u: { first_name: string; last_name: string }) => `${u.first_name} ${u.last_name}`;

/** Une action sur les jurys : à la réussite, tout ce qui en dépend est rechargé. */
function useJuryAction<V>(fn: (vars: V) => Promise<unknown>) {
  const queryClient = useQueryClient();
  return useMutation({ mutationFn: fn, onSuccess: () => queryClient.invalidateQueries() });
}

function Errors({ error }: { error: unknown }) {
  return error ? (
    <p role="alert" className="text-red-800">
      {apiErrorMessages(error).join(" ")}
    </p>
  ) : null;
}

/** Un jury : ses membres, ses PAÉ finaux, l'affectation des étudiants. */
function JuryCard({ jury, roster }: { jury: Jury; roster: readonly FinalRosterEntry[] }) {
  const id = useId();
  const [candidate, setCandidate] = useState("");
  const [chosen, setChosen] = useState<string[]>([]);
  const setMembers = useJuryAction((members: string[]) => v1JuriesMembersUpdate(jury.uuid, { members }));
  const assign = useJuryAction((students: string[]) => v1JuriesAssignCreate(jury.uuid, { students }));
  const unassign = useJuryAction((final: string) => v1JuriesUnassignCreate(jury.uuid, { final }));
  const remove = useJuryAction(() => v1JuriesDestroy(jury.uuid));
  const memberIds = jury.members.map((m) => m.uuid);
  const assignable = roster.filter((r) => r.jury !== jury.uuid);

  return (
    <section aria-labelledby={`${id}-nom`} className="space-y-3 rounded-md border border-trait p-4">
      <header className="flex flex-wrap items-baseline justify-between gap-2">
        <h4 id={`${id}-nom`} className="font-semibold">
          {jury.name}
          {jury.deadline && <span className="font-normal text-slate-600"> · à évaluer avant le {new Date(jury.deadline).toLocaleDateString("fr-FR")}</span>}
        </h4>
        <button type="button" className="text-sm text-red-800 underline" onClick={() => remove.mutate(undefined)} aria-label={`Supprimer le jury ${jury.name}`}>
          Supprimer
        </button>
      </header>
      <Errors error={setMembers.error ?? assign.error ?? unassign.error ?? remove.error} />

      <div className="space-y-1">
        <h5 className="text-sm font-semibold">Membres</h5>
        {jury.members.length === 0 ? (
          <p className="text-sm text-slate-600">Aucun membre pour l'instant.</p>
        ) : (
          <ul className="flex flex-wrap gap-2 text-sm">
            {jury.members.map((m) => (
              <li key={m.uuid} className="flex items-center gap-1 rounded bg-papier px-2 py-0.5">
                {fullName(m)}
                <button
                  type="button"
                  className="text-red-800"
                  aria-label={`Retirer ${fullName(m)} du jury ${jury.name}`}
                  onClick={() => setMembers.mutate(memberIds.filter((x) => x !== m.uuid))}
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        )}
        {jury.candidates.length > 0 && (
          <div className="flex flex-wrap items-end gap-2">
            <label className="flex flex-col text-sm" htmlFor={`${id}-membre`}>
              Ajouter un membre
              <select id={`${id}-membre`} className={INPUT} value={candidate} onChange={(e) => setCandidate(e.target.value)}>
                <option value="">Choisir…</option>
                {jury.candidates.map((c) => (
                  <option key={c.uuid} value={c.uuid}>
                    {fullName(c)}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="button"
              className={BUTTON_SECONDARY}
              disabled={!candidate || setMembers.isPending}
              onClick={() => setMembers.mutate([...memberIds, candidate], { onSuccess: () => setCandidate("") })}
            >
              Ajouter
            </button>
          </div>
        )}
      </div>

      <div className="space-y-1">
        <h5 className="text-sm font-semibold">PAÉ finaux affectés ({jury.finals.length})</h5>
        {jury.finals.length > 0 && (
          <ul className="space-y-0.5 text-sm">
            {jury.finals.map((f) => (
              <li key={f.uuid} className="flex flex-wrap items-center gap-2">
                <Link to={`/pae-final/${f.uuid}`} className="text-vernis underline">
                  {fullName(f.student)}
                </Link>
                <span className="text-slate-600">{STATE_LABELS[f.state]}</span>
                <button type="button" className="text-vernis underline" onClick={() => unassign.mutate(f.uuid)} aria-label={`Retirer ${fullName(f.student)} du jury ${jury.name}`}>
                  Retirer
                </button>
              </li>
            ))}
          </ul>
        )}
        {assignable.length > 0 && (
          <fieldset className="space-y-1">
            <legend className="text-sm">Affecter des étudiants à ce jury</legend>
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
              {assignable.map((r) => (
                <label key={r.student.uuid} className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={chosen.includes(r.student.uuid)}
                    onChange={(e) => setChosen(e.target.checked ? [...chosen, r.student.uuid] : chosen.filter((x) => x !== r.student.uuid))}
                  />
                  {fullName(r.student)}
                  {r.jury_name && <span className="text-slate-600">({r.jury_name})</span>}
                </label>
              ))}
            </div>
            <button
              type="button"
              className={BUTTON_SECONDARY}
              disabled={chosen.length === 0 || assign.isPending}
              onClick={() => assign.mutate(chosen, { onSuccess: () => setChosen([]) })}
            >
              Affecter au jury
            </button>
          </fieldset>
        )}
      </div>
    </section>
  );
}

/** Nouveau jury pour la demande : un nom, une date limite d'évaluation facultative. */
function NewJury({ request }: { request: FinalRequest }) {
  const id = useId();
  const [name, setName] = useState("");
  const [deadline, setDeadline] = useState("");
  const create = useJuryAction(() => v1JuriesCreate({ request: request.uuid, name, deadline: deadline || null }));
  return (
    <form
      aria-label={`Nouveau jury pour ${request.title}`}
      className="flex flex-wrap items-end gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutate(undefined, {
          onSuccess: () => {
            setName("");
            setDeadline("");
          },
        });
      }}
    >
      <label className="flex flex-col text-sm" htmlFor={`${id}-nom`}>
        Nom du jury
        <input id={`${id}-nom`} required maxLength={120} className={INPUT} value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <label className="flex flex-col text-sm" htmlFor={`${id}-date`}>
        À évaluer avant le (facultatif)
        <input id={`${id}-date`} type="date" className={INPUT} value={deadline} onChange={(e) => setDeadline(e.target.value)} />
      </label>
      <button type="submit" className={BUTTON_PRIMARY} disabled={!name.trim() || create.isPending}>
        Créer le jury
      </button>
      <Errors error={create.error} />
    </form>
  );
}

/** Jurys d'une demande : le directeur des études les constitue et leur affecte les PAÉ finaux. */
export function RequestJuries({ request, roster }: { request: FinalRequest; roster: readonly FinalRosterEntry[] }) {
  const juries = useV1JuriesList({ request: request.uuid });
  return (
    <section aria-label={`Jurys, ${request.title}`} className="space-y-3 border-t border-trait pt-3">
      <h3 className="font-semibold">Jurys</h3>
      {juries.isError && <p role="alert">Impossible de charger les jurys.</p>}
      {juries.data?.length === 0 && <p className="text-sm text-slate-600">Aucun jury pour cette demande.</p>}
      {juries.data?.map((j) => (
        <JuryCard key={j.uuid} jury={j} roster={roster} />
      ))}
      <NewJury request={request} />
    </section>
  );
}
