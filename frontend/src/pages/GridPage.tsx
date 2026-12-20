import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";

import { DraftEditor } from "../components/grids/DraftEditor";
import { GridContentView } from "../components/grids/GridContentView";
import { NewGridForm } from "../components/grids/NewGridForm";
import { VersionChanges, VersionHistory } from "../components/grids/VersionHistory";
import { useMe } from "../hooks/useMe";
import { usePageTitle } from "../hooks/usePageTitle";
import {
  useV1GridsRetrieve,
  useV1GridVersionsRetrieve,
  v1GridsDestroy,
  v1GridsNewVersionCreate,
  v1GridsPartialUpdate,
} from "../lib/api/generated/endpoints/v1/v1";
import type { Grid } from "../lib/api/generated/model";
import { gridErrorMessages } from "../lib/grids";
import { formatDate } from "../lib/traces";
import { BUTTON_PRIMARY, BUTTON_SECONDARY, INPUT } from "../lib/ui";

const LINK_BUTTON = "text-sm text-vernis underline underline-offset-2";

function TitleForm({ grid, onClose }: { grid: Grid; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [title, setTitle] = useState(grid.title);
  const [description, setDescription] = useState(grid.description ?? "");
  const save = useMutation({
    mutationFn: () => v1GridsPartialUpdate(grid.uuid, { title, description }),
    onSuccess: async () => {
      await queryClient.invalidateQueries();
      onClose();
    },
  });
  return (
    <form
      aria-label="Titre et description de la grille"
      className="space-y-2 rounded-md border border-trait bg-white p-3"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <label className="flex flex-col gap-1 text-sm">
        <span className="font-medium">Titre</span>
        <input className={INPUT} value={title} onChange={(e) => setTitle(e.target.value)} required />
      </label>
      <label className="flex flex-col gap-1 text-sm">
        <span className="font-medium">Description</span>
        <textarea rows={3} className={INPUT} value={description} onChange={(e) => setDescription(e.target.value)} />
      </label>
      {save.isError && (
        <p role="alert" className="text-niveau-nacq">
          {gridErrorMessages(save.error).join(" ")}
        </p>
      )}
      <div className="flex gap-3">
        <button type="submit" className={BUTTON_PRIMARY} disabled={title.trim() === "" || save.isPending}>
          Enregistrer
        </button>
        <button type="button" className={BUTTON_SECONDARY} onClick={onClose}>
          Annuler
        </button>
      </div>
    </form>
  );
}

/** La version choisie dans l'historique : en lecture, ou son brouillon à modifier. */
function SelectedVersion({ uuid }: { uuid: string }) {
  const version = useV1GridVersionsRetrieve(uuid);
  if (version.isError) return <p role="alert">Version introuvable.</p>;
  if (!version.data) return <p role="status">Chargement de la version…</p>;
  const v = version.data;
  const draft = v.published_at === null;
  return (
    <section aria-labelledby="titre-version" className="min-w-0 space-y-4">
      <header>
        <h2 id="titre-version" className="font-display text-xl font-semibold">
          Version {v.number}
          {draft ? ", brouillon" : ""}
        </h2>
        <p className="text-sm text-slate-600">
          {draft
            ? `Commencée le ${formatDate(v.created_at)}${v.created_by ? ` par ${v.created_by.first_name} ${v.created_by.last_name}` : ""}.`
            : `Publiée le ${formatDate(v.published_at as string)}${v.published_by ? ` par ${v.published_by.first_name} ${v.published_by.last_name}` : ""}. Elle ne change plus.`}
        </p>
        {!draft && v.note && <p className="mt-1">{v.note}</p>}
      </header>
      {v.previous && <VersionChanges previous={v.previous} content={v.content} number={v.number} />}
      {draft && v.can_edit ? <DraftEditor key={v.uuid} version={v} /> : <GridContentView content={v.content} />}
    </section>
  );
}

type Panel = "title" | "copy" | "derive" | "delete" | null;

/** Une grille : son historique de versions, la version choisie, et ce qu'on peut en faire. */
export default function GridPage() {
  const { uuid = "" } = useParams();
  const { me, writesGrids } = useMe();
  if (me && !writesGrids) return <p>Cette page est réservée aux enseignants.</p>;
  if (!me) return <p role="status">Chargement…</p>;
  // Une autre grille (après une copie, par exemple) repart d'un état vierge : panneaux fermés.
  return <GridView key={uuid} uuid={uuid} />;
}

function GridView({ uuid }: { uuid: string }) {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const grid = useV1GridsRetrieve(uuid);
  const [panel, setPanel] = useState<Panel>(null);
  usePageTitle(grid.data?.title ?? "Grille");

  const newVersion = useMutation({
    mutationFn: () => v1GridsNewVersionCreate(uuid),
    onSuccess: async (version) => {
      await queryClient.invalidateQueries();
      void navigate(`?version=${version.uuid}`);
    },
  });
  const remove = useMutation({
    mutationFn: () => v1GridsDestroy(uuid),
    onSuccess: async () => {
      await queryClient.invalidateQueries();
      void navigate("/grilles");
    },
  });

  if (grid.isError) return <p role="alert">Grille introuvable.</p>;
  if (!grid.data) return <p role="status">Chargement de la grille…</p>;
  const g = grid.data;
  const selected = params.get("version") ?? g.draft_version ?? g.current_version ?? undefined;
  const failure = newVersion.error ?? remove.error;

  return (
    <article aria-labelledby="titre-grille" className="space-y-6">
      <header className="space-y-2">
        <Link to="/grilles" className={LINK_BUTTON}>
          Toutes les grilles
        </Link>
        <h1 id="titre-grille" className="font-display text-2xl font-bold">
          {g.title}
        </h1>
        <p className="text-sm text-slate-600">
          {g.situation_detail ? `Pour « ${g.situation_detail.title} ». ` : g.is_default ? "Grille par défaut du département. " : "Grille du département. "}
          {g.author ? `Par ${g.author.first_name} ${g.author.last_name}.` : "Livrée avec Jalonia."}
          {g.derived_from && (
            <>
              {" "}
              D'après{" "}
              <Link to={`/grilles/${g.derived_from.grid}?version=${g.derived_from.version}`} className="text-vernis underline underline-offset-2">
                « {g.derived_from.title} », version {g.derived_from.number}
              </Link>
              .
            </>
          )}
        </p>
        {g.description && <p className="max-w-prose whitespace-pre-line text-slate-800">{g.description}</p>}
        <div className="flex flex-wrap gap-3 pt-1">
          {g.can_edit && g.draft_version === null && (
            <button type="button" className={BUTTON_PRIMARY} disabled={newVersion.isPending} onClick={() => newVersion.mutate()}>
              Nouvelle version
            </button>
          )}
          {g.current_version && (
            <>
              <button type="button" className={BUTTON_SECONDARY} onClick={() => setPanel("copy")}>
                Copier
              </button>
              <button type="button" className={BUTTON_SECONDARY} onClick={() => setPanel("derive")}>
                Dériver pour une SAÉ
              </button>
            </>
          )}
          {g.can_edit && (
            <button type="button" className={LINK_BUTTON} onClick={() => setPanel("title")}>
              Modifier le titre
            </button>
          )}
          {g.can_delete && (
            <button type="button" className={`${LINK_BUTTON} text-niveau-nacq`} onClick={() => setPanel("delete")}>
              Supprimer la grille
            </button>
          )}
        </div>
        {g.can_edit && g.draft_version !== null && g.current_version !== null && (
          <p className="text-sm text-slate-600">Une nouvelle version est en brouillon : terminez-la ou abandonnez-la avant d'en commencer une autre.</p>
        )}
      </header>

      {panel === "title" && <TitleForm grid={g} onClose={() => setPanel(null)} />}
      {(panel === "copy" || panel === "derive") && (
        <NewGridForm key={panel} source={g} initialTarget={panel === "derive" ? "situation" : "department"} onClose={() => setPanel(null)} />
      )}
      {panel === "delete" && (
        <div role="group" aria-label="Confirmer la suppression" className="space-y-2 rounded-md border border-niveau-nacq bg-white p-3">
          <p>La grille « {g.title} » n'a jamais été publiée : elle sera supprimée avec son brouillon.</p>
          <span className="flex gap-3">
            <button type="button" className={BUTTON_PRIMARY} disabled={remove.isPending} onClick={() => remove.mutate()}>
              Oui, supprimer
            </button>
            <button type="button" className={BUTTON_SECONDARY} onClick={() => setPanel(null)}>
              Garder la grille
            </button>
          </span>
        </div>
      )}
      {failure && (
        <p role="alert" className="text-niveau-nacq">
          {gridErrorMessages(failure).join(" ")}
        </p>
      )}

      <div className="grid gap-6 lg:grid-cols-[15rem_minmax(0,1fr)]">
        <VersionHistory grid={g} selected={selected} />
        {selected && <SelectedVersion key={selected} uuid={selected} />}
      </div>
    </article>
  );
}
