import { useMutation } from "@tanstack/react-query";
import { useId, useState } from "react";
import { useNavigate } from "react-router";

import { useAction } from "../../hooks/useAction";
import {
  v1PresentationsAddItemCreate,
  v1PresentationsCommentCreate,
  v1PresentationsDestroy,
  v1PresentationsMoveItemCreate,
  v1PresentationsPartialUpdate,
  v1PresentationsRemoveItemCreate,
  v1PresentationsResolveCommentCreate,
  v1PresentationsUpdateItemCreate,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { Presentation, PresentationItem, PresentationTemplateEnum } from "../../lib/api/generated/model";
import { PdfExport } from "../pae/PdfExport";
import { ErrorText, ItemEditor, ItemView, type ItemActions } from "./PresentationItems";
import { ShareLinks } from "./ShareLinks";
import { SoftSkillSection } from "./SoftSkillSection";
import { formatDeadline } from "../../lib/finals";
import { TEMPLATE_LABELS, TEMPLATES } from "../../lib/presentation";
import { BUTTON_PRIMARY, BUTTON_SECONDARY, INPUT } from "../../lib/ui";

/** Commentaires de l'équipe sur un élément : l'équipe en ajoute, l'étudiant les marque traités. Jamais exportés. */
function Comments({ presentation, item }: { presentation: Presentation; item: PresentationItem }) {
  const id = useId();
  const [text, setText] = useState("");
  const add = useAction(() => v1PresentationsCommentCreate(presentation.uuid, { item: item.id, text }));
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

function Exports({ presentation }: { presentation: Presentation }) {
  const base = `/api/v1/presentations/${presentation.uuid}/export/`;
  return (
    <div className="space-y-1 text-sm">
      <p className="font-semibold">Exporter pour un recruteur :</p>
      {TEMPLATES.map((template) => (
        <p key={template} className="flex flex-wrap items-center gap-3" role="group" aria-label={`Exporter : ${TEMPLATE_LABELS[template]}`}>
          <span>
            {TEMPLATE_LABELS[template]}
            {template === presentation.template && " (modèle du portfolio)"} :
          </span>
          <a href={`${base}?as=html&template=${template}`} download className="text-vernis underline">
            page web (HTML)
          </a>
          <a href={`${base}?as=markdown&template=${template}`} download className="text-vernis underline">
            texte (Markdown)
          </a>
          <PdfExport
            url={base}
            params={{ template }}
            label="PDF"
            fallback={template === "profile" ? "profil-de-competences.pdf" : "portfolio-entreprise.pdf"}
          />
        </p>
      ))}
    </div>
  );
}

function Header({ presentation }: { presentation: Presentation }) {
  const id = useId();
  const navigate = useNavigate();
  const [title, setTitle] = useState(presentation.title);
  const [intro, setIntro] = useState(presentation.intro ?? "");
  const [template, setTemplate] = useState<PresentationTemplateEnum>(presentation.template ?? "document");
  const [deleting, setDeleting] = useState(false);
  const save = useAction(() => v1PresentationsPartialUpdate(presentation.uuid, { title, intro, template }));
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
      <label className="flex flex-col text-sm" htmlFor={`${id}-modele`}>
        Modèle, pour les exports et les nouveaux liens
        <select
          id={`${id}-modele`}
          className={INPUT}
          value={template}
          onChange={(e) => setTemplate(e.target.value as PresentationTemplateEnum)}
        >
          {TEMPLATES.map((t) => (
            <option key={t} value={t}>
              {TEMPLATE_LABELS[t]}
            </option>
          ))}
        </select>
      </label>
      {template === "profile" && (
        <p className="text-sm text-slate-600">
          Le profil de compétences tient sur une page : par compétence puis par savoir-être, les titres de vos éléments,
          sans texte ni fichier.
        </p>
      )}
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

const proofActions = (uuid: string): ItemActions => ({
  update: (data) => v1PresentationsUpdateItemCreate(uuid, data),
  move: (data) => v1PresentationsMoveItemCreate(uuid, data),
  remove: (data) => v1PresentationsRemoveItemCreate(uuid, data),
});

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
      <Exports presentation={presentation} />
      {edit && <ShareLinks presentation={presentation} />}
      {edit && <AddProof presentation={presentation} />}
      {presentation.competences.length === 0 && <p>Aucune preuve pour l'instant.</p>}
      {presentation.competences.map((group) => (
        <section key={group.competence.uuid} aria-labelledby={`competence-${group.competence.uuid}`} className="space-y-3">
          <h2 id={`competence-${group.competence.uuid}`} className="font-display text-xl font-semibold">
            {group.competence.name || group.competence.short_name}
          </h2>
          {group.items.map((item, i) => (
            <div key={item.id} className="space-y-2">
              {edit ? (
                <ItemEditor
                  key={`${item.title}-${item.text}`}
                  item={item}
                  index={i}
                  count={group.items.length}
                  actions={proofActions(presentation.uuid)}
                  warning={item.validated ? undefined : "Cette preuve n'est plus validée : retirez-la ou attendez sa nouvelle validation."}
                  textLabel="Ce que vous savez faire, sans code d'AC ni nom de SAÉ"
                />
              ) : (
                <ItemView item={item} />
              )}
              <Comments presentation={presentation} item={item} />
            </div>
          ))}
        </section>
      ))}
      <SoftSkillSection presentation={presentation} />
    </div>
  );
}
