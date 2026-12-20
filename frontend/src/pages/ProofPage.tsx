import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { ProofForm } from "../components/pae/ProofForm";
import { ProofStateBadge } from "../components/pae/ProofStateBadge";
import { ProofWorkflow } from "../components/pae/ProofWorkflow";
import { ContextForm } from "../components/traces/ContextForm";
import { usePageTitle } from "../hooks/usePageTitle";
import {
  getV1ProofsRetrieveQueryKey,
  useV1PortfoliosRetrieve,
  useV1ProofsRetrieve,
  v1ProofsDestroy,
} from "../lib/api/generated/endpoints/v1/v1";
import type { Trace } from "../lib/api/generated/model";
import { httpStatus } from "../lib/http";
import { PROOF_STATUS_LABELS } from "../lib/pae";
import { apiErrorMessages } from "../lib/situations";
import { fileUrl, formatDate, thumbUrl, TRACE_KIND_LABELS } from "../lib/traces";

/** Une trace de la preuve, avec sa contextualisation. */
function TraceBlock({ trace: t, position, onSaved }: { trace: Trace; position?: number; onSaved: () => void }) {
  return (
    <article aria-label={t.title} className="space-y-2 rounded border border-slate-200 p-4">
      <h3 className="font-semibold">
        {position !== undefined && <span className="tabular-nums text-slate-600">{position}. </span>}
        {t.title}
      </h3>
      <p className="text-sm text-slate-700">
        {[TRACE_KIND_LABELS[t.kind], t.situation.title, formatDate(t.captured_at)].join(" · ")} ·{" "}
        <Link to={`/traces/${t.uuid}`} className="underline">
          ouvrir la trace
        </Link>
      </p>
      {t.body && <p className="whitespace-pre-line">{t.body}</p>}
      {t.url && (
        <p>
          <a href={t.url} target="_blank" rel="noopener noreferrer" className="text-jalonia-700 underline">
            {t.url}
          </a>
        </p>
      )}
      <ul className="flex flex-wrap gap-3">
        {t.files.map((f) => (
          <li key={f.id}>
            {f.mime.startsWith("image/") ? (
              <a href={fileUrl(f.sha256)} target="_blank" rel="noopener noreferrer">
                <img src={thumbUrl(f.sha256)} alt={f.caption || "Photo de la trace"} className="h-32 rounded" />
              </a>
            ) : (
              <a href={fileUrl(f.sha256)} className="text-jalonia-700 underline">
                {f.caption || "Télécharger le fichier"}
              </a>
            )}
          </li>
        ))}
      </ul>
      {/* Une trace déjà contextualisée garde son formulaire replié : la preuve se lit d'un coup d'œil. */}
      <details open={t.context_status === "to_contextualize"} className="group">
        <summary className="cursor-pointer font-semibold">
          Contextualisation
          {t.context_status === "to_contextualize" ? (
            <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-xs font-normal text-amber-900">à compléter</span>
          ) : (
            <span className="ml-2 text-sm font-normal text-slate-600">faite</span>
          )}
        </summary>
        <div className="mt-2">
          <ContextForm key={t.uuid} trace={t} onSaved={onSaved} />
        </div>
      </details>
    </article>
  );
}

/** Une preuve : ses traces (non copiées), éventuellement de plusieurs SAÉ, ses AC, ses CE et l'analyse « prouver ». */
export default function ProofPage() {
  const { uuid = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const proof = useV1ProofsRetrieve(uuid);
  const portfolioId = proof.data?.portfolio ?? "";
  const portfolio = useV1PortfoliosRetrieve(portfolioId, { query: { enabled: portfolioId !== "" } });
  const [confirmRemove, setConfirmRemove] = useState(false);
  usePageTitle(proof.data ? `Preuve : ${proof.data.title}` : "Preuve");

  const remove = useMutation({
    mutationFn: () => v1ProofsDestroy(uuid),
    onSuccess: () => {
      void queryClient.invalidateQueries();
      void navigate(`/pae/${portfolioId}`);
    },
  });

  if (proof.isError) {
    return (
      <p role="alert">
        {httpStatus(proof.error) === 404 ? "Cette preuve n'existe pas ou ne vous est pas accessible." : "Impossible de charger la preuve."}
      </p>
    );
  }
  const p = proof.data;
  if (!p) return <p role="status">Chargement de la preuve…</p>;

  return (
    <article aria-labelledby="titre-preuve" className="space-y-6">
      <p>
        <Link to={`/pae/${p.portfolio}`} className="text-sm underline">
          ← PAÉ {p.competence.short_name}
        </Link>
      </p>
      <h1 id="titre-preuve" className="text-2xl font-bold">
        Preuve : {p.title}
      </h1>
      <p className="text-slate-700">
        <ProofStateBadge state={p.state} /> {p.competence.short_name} · preuve {PROOF_STATUS_LABELS[p.status]}
        {p.status === "incomplete" && " (il faut des traces toutes contextualisées, au moins un AC et les trois réponses)"}
      </p>
      <p className="text-sm text-slate-700">
        Issue de : {p.situations.map((s) => s.title).join(", ")}
        {` · ${p.student.first_name} ${p.student.last_name}`}
      </p>

      <section aria-labelledby="titre-traces-preuve" className="space-y-3">
        <h2 id="titre-traces-preuve" className="text-lg font-semibold">
          {p.traces.length > 1 ? `Les ${p.traces.length} traces` : "La trace"}
        </h2>
        {p.traces.map((t, i) => (
          <TraceBlock
            key={t.uuid}
            trace={t}
            position={p.traces.length > 1 ? i + 1 : undefined}
            onSaved={() => void queryClient.invalidateQueries({ queryKey: getV1ProofsRetrieveQueryKey(uuid) })}
          />
        ))}
      </section>

      {portfolio.data ? (
        <ProofForm key={p.uuid} proof={p} portfolio={portfolio.data} />
      ) : (
        <p role="status">Chargement des AC…</p>
      )}

      {/* Après la preuve : l'enseignant décide une fois qu'il l'a lue. */}
      <ProofWorkflow proof={p} />

      {p.can_delete && (
        <div className="flex flex-wrap gap-3">
          {confirmRemove ? (
            <>
              <button type="button" className="rounded bg-red-700 px-3 py-1.5 text-white disabled:opacity-50" disabled={remove.isPending} onClick={() => remove.mutate()}>
                Confirmer le retrait
              </button>
              <button type="button" className="rounded border border-slate-300 px-3 py-1.5" onClick={() => setConfirmRemove(false)}>
                Garder la preuve
              </button>
            </>
          ) : (
            <button type="button" className="rounded border border-red-700 px-3 py-1.5 text-red-800" onClick={() => setConfirmRemove(true)}>
              Retirer du PAÉ
            </button>
          )}
          <p className="w-full text-sm text-slate-600">Retirer la preuve ne supprime pas la trace de votre bibliothèque.</p>
        </div>
      )}
      {remove.isError && <p role="alert">{apiErrorMessages(remove.error).join(" ")}</p>}
    </article>
  );
}
