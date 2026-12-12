import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import { useV1SoftSkillsList, v1SoftSkillsCreate, v1SoftSkillsPartialUpdate } from "../../lib/api/generated/endpoints/v1/v1";
import type { PatchedSoftSkill, SoftSkill } from "../../lib/api/generated/model";
import { apiErrorMessages } from "../../lib/situations";
import { BUTTON_PRIMARY, BUTTON_SECONDARY, INPUT } from "../../lib/ui";

function useSave() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ uuid, data }: { uuid: string; data: PatchedSoftSkill }) => v1SoftSkillsPartialUpdate(uuid, data),
    onSuccess: () => queryClient.invalidateQueries(),
  });
}

function Row({ skill, previous, next }: { skill: SoftSkill; previous?: SoftSkill; next?: SoftSkill }) {
  const id = useId();
  const [name, setName] = useState(skill.name);
  const [description, setDescription] = useState(skill.description ?? "");
  const save = useSave();
  const archived = Boolean(skill.archived_at);
  // Échange d'ordre avec le voisin : deux mises à jour.
  const swap = (other: SoftSkill) => {
    save.mutate({ uuid: skill.uuid, data: { order: other.order ?? 0 } });
    save.mutate({ uuid: other.uuid, data: { order: skill.order ?? 0 } });
  };
  return (
    <li>
      <form
        aria-label={`Savoir-être : ${skill.name}`}
        className={`flex flex-wrap items-end gap-2 ${archived ? "opacity-60" : ""}`}
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate({ uuid: skill.uuid, data: { name, description } });
        }}
      >
        <label className="flex flex-col text-sm" htmlFor={`${id}-nom`}>
          Nom
          <input id={`${id}-nom`} className={INPUT} value={name} maxLength={100} required onChange={(e) => setName(e.target.value)} />
        </label>
        <label className="flex grow flex-col text-sm" htmlFor={`${id}-description`}>
          Description
          <input id={`${id}-description`} className={INPUT} value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>
        <button type="submit" className={BUTTON_SECONDARY} disabled={save.isPending}>
          Enregistrer
        </button>
        {!archived && previous && (
          <button type="button" className={BUTTON_SECONDARY} onClick={() => swap(previous)}>
            Monter
          </button>
        )}
        {!archived && next && (
          <button type="button" className={BUTTON_SECONDARY} onClick={() => swap(next)}>
            Descendre
          </button>
        )}
        <button type="button" className={BUTTON_SECONDARY} onClick={() => save.mutate({ uuid: skill.uuid, data: { archived: !archived } })}>
          {archived ? "Rétablir" : "Archiver"}
        </button>
        {save.error && (
          <p role="alert" className="w-full text-red-800">
            {apiErrorMessages(save.error).join(" ")}
          </p>
        )}
      </form>
    </li>
  );
}

function NewSkill({ code, order }: { code: string; order: number }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const create = useMutation({
    mutationFn: () => v1SoftSkillsCreate({ department: code, name, description, order }),
    onSuccess: () => {
      setName("");
      setDescription("");
      void queryClient.invalidateQueries();
    },
  });
  return (
    <form
      aria-label="Nouveau savoir-être"
      className="flex flex-wrap items-end gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutate();
      }}
    >
      <label className="flex flex-col text-sm" htmlFor={`${id}-nom`}>
        Nom du nouveau savoir-être
        <input id={`${id}-nom`} className={INPUT} value={name} maxLength={100} onChange={(e) => setName(e.target.value)} />
      </label>
      <label className="flex grow flex-col text-sm" htmlFor={`${id}-description`}>
        Description (facultative)
        <input id={`${id}-description`} className={INPUT} value={description} onChange={(e) => setDescription(e.target.value)} />
      </label>
      <button type="submit" className={BUTTON_PRIMARY} disabled={!name.trim() || create.isPending}>
        Ajouter
      </button>
      {create.error && (
        <p role="alert" className="w-full text-red-800">
          {apiErrorMessages(create.error).join(" ")}
        </p>
      )}
    </form>
  );
}

/** Grille de savoir-être du département (G9), tenue par le directeur des études. */
export function SoftSkillGrid({ code }: { code: string }) {
  const list = useV1SoftSkillsList({ department: code, archived: true });
  const skills = list.data ?? [];
  const active = skills.filter((s) => !s.archived_at);
  const archived = skills.filter((s) => s.archived_at);
  const nextOrder = Math.max(-1, ...skills.map((s) => s.order ?? 0)) + 1;
  return (
    <section aria-labelledby={`grille-savoir-etre-${code}`} className="space-y-3 rounded-md border border-trait bg-papier p-4">
      <h2 id={`grille-savoir-etre-${code}`} className="font-display text-lg font-semibold">
        Grille de savoir-être · {code}
      </h2>
      <p className="max-w-prose text-sm text-slate-700">
        Les étudiants en étiquettent leurs traces pour leur portfolio entreprise ; ils ne comptent pas dans l'évaluation des AC.
        Un savoir-être archivé n'est plus proposé, mais les étiquettes déjà posées restent.
      </p>
      {list.isError && <p role="alert">Impossible de charger la grille.</p>}
      <ul className="space-y-2">
        {active.map((s, i) => (
          <Row key={`${s.uuid}-${s.order}-${s.name}`} skill={s} previous={active[i - 1]} next={active[i + 1]} />
        ))}
      </ul>
      <NewSkill code={code} order={nextOrder} />
      {archived.length > 0 && (
        <details>
          <summary className="cursor-pointer text-sm">Archivés ({archived.length})</summary>
          <ul className="mt-2 space-y-2">
            {archived.map((s) => (
              <Row key={s.uuid} skill={s} />
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
