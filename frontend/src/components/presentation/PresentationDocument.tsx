import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";
import { useNavigate } from "react-router";

import {
  v1PresentationsAddItemCreate,
  v1PresentationsDestroy,
  v1PresentationsMoveItemCreate,
  v1PresentationsPartialUpdate,
  v1PresentationsRemoveItemCreate,
  v1PresentationsUpdateItemCreate,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { Presentation, PresentationItem, TraceFile } from "../../lib/api/generated/model";
import { apiErrorMessages } from "../../lib/situations";
import { fileUrl, thumbUrl } from "../../lib/traces";
import { BUTTON_PRIMARY, BUTTON_SECONDARY, INPUT } from "../../lib/ui";

const isImage = (f: TraceFile) => f.mime.startsWith("image/");

function FileView({ file }: { file: TraceFile }) {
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

function useAction<T>(fn: (data: T) => Promise<unknown>) {
  const queryClient = useQueryClient();
  return useMutation({ mutationFn: fn, onSuccess: () => queryClient.invalidateQueries() });
}

function ErrorText({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <p role="alert" className="text-red-800">
      {apiErrorMessages(error).join(" ")}
    </p>
  );
}

/** Un élément tel que le recruteur le lira : titre, texte, fichiers montrés. */
function ItemView({ item }: { item: PresentationItem }) {
  return (
    <article className="space-y-2">
      <h3 className="font-semibold">{item.title}</h3>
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

function ItemEditor({ presentation, item, index, count }: { presentation: string; item: PresentationItem; index: number; count: number }) {
  const id = useId();
  const [title, setTitle] = useState(item.title);
  const [text, setText] = useState(item.text);
  const [files, setFiles] = useState<number[]>(item.files.map((f) => f.id));
  const save = useAction(() => v1PresentationsUpdateItemCreate(presentation, { item: item.id, title, text, files }));
  const move = useAction((position: number) => v1PresentationsMoveItemCreate(presentation, { item: item.id, position }));
  const remove = useAction(() => v1PresentationsRemoveItemCreate(presentation, { item: item.id }));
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
      {!item.validated && (
        <p role="note" className="rounded border border-amber-400 bg-amber-50 px-2 py-1 text-sm text-amber-900">
          Cette preuve n'est plus validée : retirez-la ou attendez sa nouvelle validation.
        </p>
      )}
      <label className="flex flex-col text-sm" htmlFor={`${id}-titre`}>
        Titre, pour un recruteur
        <input id={`${id}-titre`} className={INPUT} value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} />
      </label>
      <label className="flex flex-col text-sm" htmlFor={`${id}-texte`}>
        Ce que vous savez faire, sans code d'AC ni nom de SAÉ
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

function Header({ presentation }: { presentation: Presentation }) {
  const id = useId();
  const navigate = useNavigate();
  const [title, setTitle] = useState(presentation.title);
  const [intro, setIntro] = useState(presentation.intro ?? "");
  const [deleting, setDeleting] = useState(false);
  const save = useAction(() => v1PresentationsPartialUpdate(presentation.uuid, { title, intro }));
  const destroy = useMutation({
    mutationFn: () => v1PresentationsDestroy(presentation.uuid),
    onSuccess: () => navigate("/portfolio-entreprise"),
  });
  return (
    <form
      aria-label="Titre et présentation"
      className="space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate(undefined);
      }}
    >
      <label className="flex flex-col text-sm" htmlFor={`${id}-titre`}>
        Titre
        <input id={`${id}-titre`} className={INPUT} value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} />
      </label>
      <label className="flex flex-col text-sm" htmlFor={`${id}-intro`}>
        Présentation (qui vous êtes, ce que vous cherchez)
        <textarea id={`${id}-intro`} rows={3} className={INPUT} value={intro} onChange={(e) => setIntro(e.target.value)} />
      </label>
      <ErrorText error={save.error ?? destroy.error} />
      <div className="flex flex-wrap items-center gap-2">
        <button type="submit" className={BUTTON_PRIMARY} disabled={save.isPending}>
          Enregistrer
        </button>
        {deleting ? (
          <>
            <span className="text-sm">Supprimer ce portfolio entreprise ? Vos preuves restent dans votre PAÉ.</span>
            <button type="button" className={BUTTON_PRIMARY} onClick={() => destroy.mutate()}>
              Confirmer la suppression
            </button>
            <button type="button" className={BUTTON_SECONDARY} onClick={() => setDeleting(false)}>
              Annuler
            </button>
          </>
        ) : (
          <button type="button" className={BUTTON_SECONDARY} onClick={() => setDeleting(true)}>
            Supprimer
          </button>
        )}
      </div>
    </form>
  );
}

function AddProof({ presentation }: { presentation: Presentation }) {
  const id = useId();
  const proofs = presentation.available_proofs ?? [];
  const [proof, setProof] = useState("");
  const add = useAction((uuid: string) => v1PresentationsAddItemCreate(presentation.uuid, { proof: uuid }));
  if (proofs.length === 0)
    return <p className="text-sm text-slate-600">Toutes vos preuves validées sont dans ce portfolio, ou vous n'en avez pas encore.</p>;
  return (
    <form
      aria-label="Ajouter une preuve validée"
      className="flex flex-wrap items-end gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (proof) add.mutate(proof, { onSuccess: () => setProof("") });
      }}
    >
      <label className="flex flex-col text-sm" htmlFor={`${id}-preuve`}>
        Preuve validée
        <select id={`${id}-preuve`} className={INPUT} value={proof} onChange={(e) => setProof(e.target.value)}>
          <option value="">Choisir…</option>
          {proofs.map((p) => (
            <option key={p.uuid} value={p.uuid}>
              {p.competence} · {p.title}
            </option>
          ))}
        </select>
      </label>
      <button type="submit" className={BUTTON_PRIMARY} disabled={!proof || add.isPending}>
        Ajouter
      </button>
      <ErrorText error={add.error} />
    </form>
  );
}

/** Le portfolio entreprise : éditeur pour l'étudiant, lecture pour son référent, son enseignant de PPP, le directeur. */
export function PresentationDocument({ presentation }: { presentation: Presentation }) {
  const edit = presentation.can_edit;
  return (
    <div className="space-y-6">
      {edit ? (
        <Header presentation={presentation} />
      ) : (
        <header className="space-y-2">
          <h1 className="font-display text-2xl font-bold">{presentation.title}</h1>
          <p className="text-slate-600">
            {presentation.student.first_name} {presentation.student.last_name}
          </p>
          {presentation.intro && <p className="whitespace-pre-line">{presentation.intro}</p>}
        </header>
      )}
      {edit && <AddProof presentation={presentation} />}
      {presentation.competences.length === 0 && <p>Aucune preuve pour l'instant.</p>}
      {presentation.competences.map((group) => (
        <section key={group.competence.uuid} aria-labelledby={`competence-${group.competence.uuid}`} className="space-y-3">
          <h2 id={`competence-${group.competence.uuid}`} className="font-display text-xl font-semibold">
            {group.competence.name || group.competence.short_name}
          </h2>
          {group.items.map((item, i) =>
            edit ? (
              <ItemEditor key={`${item.id}-${item.title}-${item.text}`} presentation={presentation.uuid} item={item} index={i} count={group.items.length} />
            ) : (
              <ItemView key={item.id} item={item} />
            ),
          )}
        </section>
      ))}
    </div>
  );
}
