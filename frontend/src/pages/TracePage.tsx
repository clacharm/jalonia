import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { UseAsProof } from "../components/pae/UseAsProof";
import { TraceSoftSkills } from "../components/presentation/TraceSoftSkills";
import { ContextForm } from "../components/traces/ContextForm";
import { TraceLinks } from "../components/traces/TraceLinks";
import { usePageTitle } from "../hooks/usePageTitle";
import {
  getV1TracesListQueryKey,
  getV1TracesRetrieveQueryKey,
  useV1TracesRetrieve,
  v1TracesDestroy,
  v1TracesPartialUpdate,
} from "../lib/api/generated/endpoints/v1/v1";
import type { Trace } from "../lib/api/generated/model";
import { httpStatus } from "../lib/http";
import { apiErrorMessages } from "../lib/situations";
import { fileUrl, formatDate, formatSize, thumbUrl, TRACE_KIND_LABELS } from "../lib/traces";

function EditForm({ trace, onDone }: { trace: Trace; onDone: () => void }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [title, setTitle] = useState(trace.title);
  const [body, setBody] = useState(trace.body ?? "");
  const [url, setUrl] = useState(trace.url ?? "");
  const update = useMutation({
    mutationFn: () => v1TracesPartialUpdate(trace.uuid, { title: title.trim(), body, url: url.trim() }),
    onSuccess: (updated) => {
      queryClient.setQueryData(getV1TracesRetrieveQueryKey(trace.uuid), updated);
      void queryClient.invalidateQueries({ queryKey: getV1TracesListQueryKey() });
      onDone();
    },
  });
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        update.mutate();
      }}
      className="space-y-3 rounded border border-slate-200 p-4"
    >
      <div className="flex flex-col">
        <label htmlFor={`${id}-title`}>Titre</label>
        <input id={`${id}-title`} className="rounded border border-slate-300 px-2 py-1" value={title} onChange={(e) => setTitle(e.target.value)} />
      </div>
      <div className="flex flex-col">
        <label htmlFor={`${id}-body`}>Texte</label>
        <textarea id={`${id}-body`} rows={4} className="rounded border border-slate-300 px-2 py-1" value={body} onChange={(e) => setBody(e.target.value)} />
      </div>
      <div className="flex flex-col">
        <label htmlFor={`${id}-url`}>Lien</label>
        <input id={`${id}-url`} type="url" className="rounded border border-slate-300 px-2 py-1" value={url} onChange={(e) => setUrl(e.target.value)} />
      </div>
      {update.isError && (
        <ul role="alert" className="list-inside list-disc text-red-800">
          {apiErrorMessages(update.error).map((m) => (
            <li key={m}>{m}</li>
          ))}
        </ul>
      )}
      <div className="flex gap-3">
        <button type="submit" disabled={update.isPending} className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50">
          Enregistrer
        </button>
        <button type="button" onClick={onDone} className="rounded border border-slate-300 px-3 py-1.5">
          Annuler
        </button>
      </div>
    </form>
  );
}

export default function TracePage() {
  const { uuid = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const trace = useV1TracesRetrieve(uuid);
  const [editing, setEditing] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  usePageTitle(trace.data?.title ?? "Trace");

  const remove = useMutation({
    mutationFn: () => v1TracesDestroy(uuid),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: getV1TracesListQueryKey() });
      void navigate("/bibliotheque");
    },
  });

  if (trace.isError) {
    return (
      <p role="alert">
        {httpStatus(trace.error) === 404 ? "Cette trace n'existe pas ou ne vous est pas accessible." : "Impossible de charger la trace."}
      </p>
    );
  }
  const t = trace.data;
  if (!t) return <p role="status">Chargement de la trace…</p>;

  return (
    <article aria-labelledby="titre-trace" className="space-y-5">
      <p>
        <Link to={`/situations/${t.situation.uuid}`} className="text-sm underline">
          ← {t.situation.title}
        </Link>
      </p>
      <h1 id="titre-trace" className="text-2xl font-bold">
        {t.title}
      </h1>
      <p className="text-slate-700">
        {[TRACE_KIND_LABELS[t.kind], `${t.owner.first_name} ${t.owner.last_name}`, `déposée le ${formatDate(t.captured_at)}`].join(" · ")}
      </p>

      {editing ? (
        <EditForm trace={t} onDone={() => setEditing(false)} />
      ) : (
        <>
          {t.body && <p className="whitespace-pre-line">{t.body}</p>}
          {t.url && (
            <p>
              <a href={t.url} target="_blank" rel="noopener noreferrer" className="text-jalonia-700 underline">
                {t.url}
              </a>
            </p>
          )}
        </>
      )}

      {t.files.length > 0 && (
        <section aria-labelledby="titre-fichiers" className="space-y-2">
          <h2 id="titre-fichiers" className="text-lg font-semibold">
            Fichiers
          </h2>
          <ul className="grid gap-3 sm:grid-cols-2">
            {t.files.map((f) => (
              <li key={f.id} className="rounded border border-slate-200 p-2">
                {f.mime.startsWith("image/") ? (
                  <a href={fileUrl(f.sha256)} target="_blank" rel="noopener noreferrer">
                    <img src={thumbUrl(f.sha256, 1024)} alt={f.caption || "Photo de la trace"} className="max-h-64 rounded" />
                  </a>
                ) : (
                  <a href={fileUrl(f.sha256)} className="text-jalonia-700 underline">
                    {f.caption || "Télécharger le fichier"}
                  </a>
                )}
                <p className="text-xs text-slate-600">
                  {f.caption} · {formatSize(f.size)}
                </p>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section aria-labelledby="titre-contexte" className="space-y-2">
        <h2 id="titre-contexte" className="text-lg font-semibold">
          Contextualisation
          {t.context_status === "to_contextualize" && (
            <>
              {" "}
              <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-xs font-normal text-amber-900">à compléter</span>
            </>
          )}
        </h2>
        <ContextForm key={t.uuid} trace={t} />
      </section>

      <TraceLinks key={`liens-${t.uuid}`} trace={t} />

      <TraceSoftSkills trace={t.uuid} editable={t.can_edit} />

      {(t.can_edit || t.uses.length > 0) && <UseAsProof trace={t} />}

      {t.can_edit && !editing && (
        <div className="flex flex-wrap gap-3">
          <button type="button" className="rounded border border-jalonia-700 px-3 py-1.5" onClick={() => setEditing(true)}>
            Modifier la trace
          </button>
          {confirmDelete ? (
            <>
              <button type="button" className="rounded bg-red-700 px-3 py-1.5 text-white disabled:opacity-50" disabled={remove.isPending} onClick={() => remove.mutate()}>
                Confirmer la suppression
              </button>
              <button type="button" className="rounded border border-slate-300 px-3 py-1.5" onClick={() => setConfirmDelete(false)}>
                Garder la trace
              </button>
            </>
          ) : (
            <button type="button" className="rounded border border-red-700 px-3 py-1.5 text-red-800" onClick={() => setConfirmDelete(true)}>
              Supprimer
            </button>
          )}
        </div>
      )}
      {remove.isError && <p role="alert">{apiErrorMessages(remove.error).join(" ")}</p>}
    </article>
  );
}
