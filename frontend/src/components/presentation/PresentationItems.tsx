import { useId, useState } from "react";

import { useAction } from "../../hooks/useAction";
import {
  v1PresentationsCommentCreate,
  v1PresentationsResolveCommentCreate,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { MoveItem, Presentation, PresentationComment, TraceFile, UpdateItem } from "../../lib/api/generated/model";
import { formatDeadline } from "../../lib/finals";
import { apiErrorMessages } from "../../lib/situations";
import { fileUrl, thumbUrl } from "../../lib/traces";
import { BUTTON_PRIMARY, BUTTON_SECONDARY, INPUT } from "../../lib/ui";

/** Ce qu'ont en commun un élément de preuve et un élément de savoir-être du portfolio entreprise. */
export type EditableItem = {
  id: number;
  title: string;
  text: string;
  files: readonly TraceFile[];
  available_files?: readonly TraceFile[];
};

export type ItemActions = {
  update: (data: UpdateItem) => Promise<unknown>;
  move: (data: MoveItem) => Promise<unknown>;
  remove: (data: { item: number }) => Promise<unknown>;
};

const isImage = (f: TraceFile) => f.mime.startsWith("image/");

export function FileView({ file }: { file: TraceFile }) {
  const label = file.caption || "Fichier";
  return isImage(file) ? (
    <figure className="space-y-1">
      <img src={thumbUrl(file.sha256)} alt={label} className="max-h-40 rounded border border-trait" />
      {file.caption && <figcaption className="text-sm text-slate-600">{file.caption}</figcaption>}
    </figure>
  ) : (
    <a href={fileUrl(file.sha256)} className="underline">
      {label}
    </a>
  );
}

export function ErrorText({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <p role="alert" className="text-red-800">
      {apiErrorMessages(error).join(" ")}
    </p>
  );
}

/** Un élément tel que le recruteur le lira : titre, texte, fichiers montrés. */
export function ItemView({ item, level = 3 }: { item: EditableItem; level?: 3 | 4 }) {
  return (
    <article className="space-y-2">
      {level === 3 ? <h3 className="font-semibold">{item.title}</h3> : <h4 className="font-semibold">{item.title}</h4>}
      {item.text && <p className="whitespace-pre-line">{item.text}</p>}
      {item.files.length > 0 && (
        <div className="flex flex-wrap gap-3">
          {item.files.map((f) => (
            <FileView key={f.id} file={f} />
          ))}
        </div>
      )}
    </article>
  );
}

/** Reformuler un élément pour un recruteur, choisir ses fichiers, l'ordonner, le retirer. */
export function ItemEditor({
  item,
  index,
  count,
  actions,
  warning,
  textLabel,
}: {
  item: EditableItem;
  index: number;
  count: number;
  actions: ItemActions;
  warning?: string;
  textLabel: string;
}) {
  const id = useId();
  const [title, setTitle] = useState(item.title);
  const [text, setText] = useState(item.text);
  const [files, setFiles] = useState<number[]>(item.files.map((f) => f.id));
  const save = useAction(() => actions.update({ item: item.id, title, text, files }));
  const move = useAction((position: number) => actions.move({ item: item.id, position }));
  const remove = useAction(() => actions.remove({ item: item.id }));
  const toggle = (file: number) => setFiles((f) => (f.includes(file) ? f.filter((x) => x !== file) : [...f, file]));
  return (
    <form
      aria-label={`Élément : ${item.title}`}
      className="space-y-2 rounded-md border border-trait bg-papier p-3"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate(undefined);
      }}
    >
      {warning && (
        <p role="note" className="rounded border border-amber-400 bg-amber-50 px-2 py-1 text-sm text-amber-900">
          {warning}
        </p>
      )}
      <label className="flex flex-col text-sm" htmlFor={`${id}-titre`}>
        Titre, pour un recruteur
        <input id={`${id}-titre`} className={INPUT} value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} />
      </label>
      <label className="flex flex-col text-sm" htmlFor={`${id}-texte`}>
        {textLabel}
        <textarea id={`${id}-texte`} rows={4} className={INPUT} value={text} onChange={(e) => setText(e.target.value)} />
      </label>
      {(item.available_files ?? []).length > 0 && (
        <fieldset className="space-y-1">
          <legend className="text-sm">Fichiers à montrer</legend>
          <div className="flex flex-wrap gap-3">
            {(item.available_files ?? []).map((f) => (
              <label key={f.id} className="flex items-center gap-1.5 text-sm">
                <input type="checkbox" checked={files.includes(f.id)} onChange={() => toggle(f.id)} />
                {f.caption || f.sha256.slice(0, 8)}
              </label>
            ))}
          </div>
        </fieldset>
      )}
      <ErrorText error={save.error ?? move.error ?? remove.error} />
      <div className="flex flex-wrap items-center gap-2">
        <button type="submit" className={BUTTON_PRIMARY} disabled={save.isPending}>
          Enregistrer
        </button>
        {save.isSuccess && !save.isPending && (
          <span role="status" className="text-sm text-vernis">
            Enregistré.
          </span>
        )}
        <button type="button" className={BUTTON_SECONDARY} disabled={index === 0} onClick={() => move.mutate(index - 1)}>
          Monter
        </button>
        <button type="button" className={BUTTON_SECONDARY} disabled={index === count - 1} onClick={() => move.mutate(index + 1)}>
          Descendre
        </button>
        <button type="button" className={BUTTON_SECONDARY} onClick={() => remove.mutate(undefined)}>
          Retirer
        </button>
      </div>
    </form>
  );
}

/** Commentaires de l'équipe sur un élément de preuve ou de savoir-être : l'équipe en ajoute, l'étudiant les marque
 * traités. Jamais exportés. */
export function Comments({
  presentation,
  item,
  target,
}: {
  presentation: Presentation;
  item: { id: number; title: string; comments: readonly PresentationComment[] };
  target: "item" | "soft_skill_item";
}) {
  const id = useId();
  const [text, setText] = useState("");
  const add = useAction(() => v1PresentationsCommentCreate(presentation.uuid, { [target]: item.id, text }));
  const resolve = useAction((comment: number) => v1PresentationsResolveCommentCreate(presentation.uuid, { comment }));
  if (item.comments.length === 0 && !presentation.can_comment) return null;
  return (
    <div className="space-y-2 border-l-4 border-trait pl-3" aria-label={`Commentaires : ${item.title}`} role="group">
      {item.comments.map((c) => (
        <div key={c.id} className={c.resolved_at ? "text-sm text-slate-500" : "text-sm"}>
          <p className="whitespace-pre-line">{c.text}</p>
          <p className="text-xs text-slate-600">
            {c.author ? `${c.author.first_name} ${c.author.last_name}` : "Auteur supprimé"}, le {formatDeadline(c.created_at)}
            {c.resolved_at && " · traité"}
          </p>
          {presentation.can_edit && !c.resolved_at && (
            <button type="button" className={BUTTON_SECONDARY} onClick={() => resolve.mutate(c.id)}>
              Marquer comme traité
            </button>
          )}
        </div>
      ))}
      {presentation.can_comment && (
        <form
          aria-label={`Commenter : ${item.title}`}
          className="flex flex-wrap items-end gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            add.mutate(undefined, { onSuccess: () => setText("") });
          }}
        >
          <label className="flex grow flex-col text-sm" htmlFor={`${id}-commentaire`}>
            Commentaire pour aider à reformuler
            <textarea id={`${id}-commentaire`} rows={2} className={INPUT} value={text} onChange={(e) => setText(e.target.value)} />
          </label>
          <button type="submit" className={BUTTON_PRIMARY} disabled={!text.trim() || add.isPending}>
            Commenter
          </button>
        </form>
      )}
      <ErrorText error={add.error ?? resolve.error} />
    </div>
  );
}
