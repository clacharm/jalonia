import { useId, useState } from "react";

import { useAction } from "../../hooks/useAction";
import {
  v1PresentationsAddSoftSkillItemCreate,
  v1PresentationsMoveSoftSkillItemCreate,
  v1PresentationsRemoveSoftSkillItemCreate,
  v1PresentationsUpdateSoftSkillItemCreate,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { Presentation, TaggedTrace } from "../../lib/api/generated/model";
import { BUTTON_PRIMARY, INPUT } from "../../lib/ui";
import { Comments, ErrorText, ItemEditor, ItemView, type ItemActions } from "./PresentationItems";

const actions = (uuid: string): ItemActions => ({
  update: (data) => v1PresentationsUpdateSoftSkillItemCreate(uuid, data),
  move: (data) => v1PresentationsMoveSoftSkillItemCreate(uuid, data),
  remove: (data) => v1PresentationsRemoveSoftSkillItemCreate(uuid, data),
});

/** Ajouter une de ses traces étiquetées d'un savoir-être. */
function AddSoftSkillTrace({ presentation }: { presentation: Presentation }) {
  const id = useId();
  const tags = presentation.available_soft_skill_traces ?? [];
  const [choice, setChoice] = useState("");
  const add = useAction(({ soft_skill, trace }: TaggedTrace) =>
    v1PresentationsAddSoftSkillItemCreate(presentation.uuid, { soft_skill, trace }),
  );
  const keyOf = (t: TaggedTrace) => `${t.soft_skill}|${t.trace}`;
  if (tags.length === 0)
    return (
      <p className="text-sm text-slate-600">
        Aucune trace à ajouter : étiquetez vos traces de savoir-être depuis leur page, elles apparaîtront ici.
      </p>
    );
  const groups = [...new Set(tags.map((t) => t.soft_skill_name))];
  return (
    <form
      aria-label="Ajouter une trace de savoir-être"
      className="flex flex-wrap items-end gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        const tag = tags.find((t) => keyOf(t) === choice);
        if (tag) add.mutate(tag, { onSuccess: () => setChoice("") });
      }}
    >
      <label className="flex flex-col text-sm" htmlFor={`${id}-trace`}>
        Trace étiquetée
        <select id={`${id}-trace`} className={INPUT} value={choice} onChange={(e) => setChoice(e.target.value)}>
          <option value="">Choisir…</option>
          {groups.map((name) => (
            <optgroup key={name} label={name}>
              {tags
                .filter((t) => t.soft_skill_name === name)
                .map((t) => (
                  <option key={keyOf(t)} value={keyOf(t)}>
                    {name} · {t.title}
                  </option>
                ))}
            </optgroup>
          ))}
        </select>
      </label>
      <button type="submit" className={BUTTON_PRIMARY} disabled={!choice || add.isPending}>
        Ajouter
      </button>
      <ErrorText error={add.error} />
    </form>
  );
}

/** Section « Savoir-être » du portfolio entreprise : des traces étiquetées, reformulées pour un recruteur. */
export function SoftSkillSection({ presentation }: { presentation: Presentation }) {
  const edit = presentation.can_edit;
  const groups = presentation.soft_skills;
  if (!edit && groups.length === 0) return null;
  return (
    <section aria-labelledby="savoir-etre" className="space-y-4">
      <h2 id="savoir-etre" className="font-display text-xl font-semibold">
        Savoir-être
      </h2>
      {edit && <AddSoftSkillTrace presentation={presentation} />}
      {groups.map((group) => (
        <div key={group.soft_skill.uuid} className="space-y-3">
          <h3 className="font-semibold text-vernis">{group.soft_skill.name}</h3>
          {group.soft_skill.description && <p className="text-sm text-slate-600">{group.soft_skill.description}</p>}
          {group.items.map((item, i) => (
            <div key={item.id} className="space-y-2">
              {edit ? (
                <ItemEditor
                  key={`${item.id}-${item.title}-${item.text}`}
                  item={item}
                  index={i}
                  count={group.items.length}
                  actions={actions(presentation.uuid)}
                  warning={item.shown ? undefined : "Cette trace ne porte plus ce savoir-être, ou a été supprimée : elle n'est plus montrée."}
                  textLabel="Comment vous l'avez montré, sans nom de SAÉ"
                />
              ) : (
                <ItemView item={item} level={4} />
              )}
              <Comments presentation={presentation} item={item} target="soft_skill_item" />
            </div>
          ))}
        </div>
      ))}
    </section>
  );
}
