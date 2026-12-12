import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import { useV1TraceSoftSkillsRetrieve, v1TraceSoftSkillsUpdate } from "../../lib/api/generated/endpoints/v1/v1";
import type { TraceSoftSkills as Tags } from "../../lib/api/generated/model";
import { apiErrorMessages } from "../../lib/situations";
import { BUTTON_PRIMARY } from "../../lib/ui";

function TagForm({ trace, tags }: { trace: string; tags: Tags }) {
  const queryClient = useQueryClient();
  const [chosen, setChosen] = useState<string[]>(tags.soft_skills.map((s) => s.uuid));
  const save = useMutation({
    mutationFn: () => v1TraceSoftSkillsUpdate(trace, { soft_skills: chosen }),
    onSuccess: () => queryClient.invalidateQueries(),
  });
  // Les savoir-être archivés déjà posés restent proposés, pour pouvoir les garder ou les retirer.
  const options = [...tags.available, ...tags.soft_skills.filter((s) => !tags.available.some((a) => a.uuid === s.uuid))];
  const toggle = (uuid: string) => setChosen((c) => (c.includes(uuid) ? c.filter((x) => x !== uuid) : [...c, uuid]));
  return (
    <form
      aria-label="Savoir-être de la trace"
      className="space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <div className="flex flex-wrap gap-x-4 gap-y-1">
        {options.map((s) => (
          <label key={s.uuid} className="flex items-center gap-1.5" title={s.description}>
            <input type="checkbox" checked={chosen.includes(s.uuid)} onChange={() => toggle(s.uuid)} />
            {s.name}
          </label>
        ))}
      </div>
      {save.error && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(save.error).join(" ")}
        </p>
      )}
      <div className="flex items-center gap-2">
        <button type="submit" className={BUTTON_PRIMARY} disabled={save.isPending}>
          Enregistrer
        </button>
        {save.isSuccess && !save.isPending && (
          <span role="status" className="text-sm text-vernis">
            Enregistré.
          </span>
        )}
      </div>
    </form>
  );
}

/** Savoir-être d'une trace (G9) : pour le portfolio entreprise seulement, jamais pour l'évaluation des AC. */
export function TraceSoftSkills({ trace, editable }: { trace: string; editable: boolean }) {
  const id = useId();
  const tags = useV1TraceSoftSkillsRetrieve(trace);
  if (!tags.data) return null;
  if (!editable && tags.data.soft_skills.length === 0) return null;
  if (editable && tags.data.available.length === 0 && tags.data.soft_skills.length === 0) return null;
  return (
    <section aria-labelledby={`${id}-titre`} className="space-y-2">
      <h2 id={`${id}-titre`} className="text-lg font-semibold">
        Savoir-être
      </h2>
      <p className="max-w-prose text-sm text-slate-600">
        Pour votre portfolio entreprise seulement : ils ne comptent pas dans l'évaluation des apprentissages critiques.
      </p>
      {editable ? (
        <TagForm key={tags.data.soft_skills.map((s) => s.uuid).join()} trace={trace} tags={tags.data} />
      ) : (
        <ul className="flex flex-wrap gap-2">
          {tags.data.soft_skills.map((s) => (
            <li key={s.uuid} className="rounded bg-vernis-soft px-2 py-0.5 text-sm">
              {s.name}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
