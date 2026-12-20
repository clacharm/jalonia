import { useMutation, useQueryClient } from "@tanstack/react-query";

import { useV1ConnectorsList, v1ConnectorsSyncCreate } from "../../lib/api/generated/endpoints/v1/v1";
import type { Connector, SyncRun } from "../../lib/api/generated/model";
import { apiErrorMessages } from "../../lib/situations";

function when(iso: string): string {
  return new Date(iso).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });
}

/** Dernière synchronisation : état, puis rapport (formsemestres, comptes, étudiants écartés, avertissements). */
function RunReport({ run }: { run: SyncRun }) {
  const r = run.report;
  const kind = run.dry_run ? "Simulation" : "Synchronisation";
  if (run.status === "running" || r === null) {
    return <p role="status">{kind} en cours depuis le {when(run.started_at)}…</p>;
  }
  if (run.status === "failed") {
    return (
      <p role="alert" className="rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">
        {kind} du {when(run.started_at)} en échec : {r.error}
      </p>
    );
  }
  return (
    <div role="status" className="space-y-2 rounded border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-900">
      <p className="font-semibold">
        {kind} du {when(run.started_at)}
        {run.triggered_by ? ` (${run.triggered_by})` : ""} : {run.dry_run ? "rien n'a été écrit." : "terminée."}
      </p>
      <ul className="list-inside list-disc">
        {r.formsemestres.map((f) => (
          <li key={`${f.title}-${f.semester}`}>
            {f.title} : S{f.semester} {f.year}
            {f.track ? `, parcours ${f.track}` : ""}, {f.students} inscrit(s)
          </li>
        ))}
        <li>
          Étudiants : {r.students_created} nouveau(x), {r.students_updated} mis à jour
        </li>
        <li>
          Inscriptions : {r.enrollments_created} nouvelle(s), {r.enrollments_updated} modifiée(s),{" "}
          {r.enrollments_unchanged} inchangée(s), {r.enrollments_archived} archivée(s)
        </li>
      </ul>
      {r.warnings.length > 0 && (
        <ul className="list-inside list-disc text-amber-900">
          {r.warnings.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      )}
      {r.skipped.length > 0 && (
        <div>
          <p className="font-semibold">{r.skipped.length} étudiant(s) écarté(s), à corriger dans ScoDoc :</p>
          <ul className="list-inside list-disc">
            {r.skipped.map((s, i) => (
              <li key={`${s.student}-${i}`}>
                {s.student} : {s.reasons.join(" ; ")}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function ConnectorSection({ connector: c }: { connector: Connector }) {
  const queryClient = useQueryClient();
  const sync = useMutation({
    mutationFn: (dryRun: boolean) => v1ConnectorsSyncCreate(c.uuid, { dry_run: dryRun }),
    onSettled: () => void queryClient.invalidateQueries(),
  });
  const running = c.last_run?.status === "running";
  const disabled = !c.can_sync || !c.credentials_present || running || sync.isPending;
  return (
    <section aria-labelledby={`scodoc-${c.uuid}`} className="space-y-3 rounded border border-slate-200 p-4">
      <h2 id={`scodoc-${c.uuid}`} className="text-lg font-semibold">
        Synchroniser avec ScoDoc ({c.department})
      </h2>
      <p className="text-sm text-slate-600">
        Lit les inscrits des semestres en cours dans ScoDoc ({c.base_url}, département {c.remote_department}) : comptes,
        groupes, parcours. Les étudiants qui ne sont plus inscrits sont archivés. ScoDoc n'est jamais modifié.
      </p>
      {!c.credentials_present && (
        <p role="alert" className="text-sm text-red-800">
          Identifiants ScoDoc absents du serveur : demandez à l'administrateur de les configurer.
        </p>
      )}
      {!c.enabled && <p className="text-sm text-slate-600">Connecteur désactivé.</p>}
      {c.last_run ? <RunReport run={c.last_run} /> : <p className="text-sm">Aucune synchronisation pour l'instant.</p>}
      {sync.isError && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(sync.error).join(" ")}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          disabled={disabled}
          className="rounded border border-jalonia-700 px-3 py-1.5 disabled:opacity-50"
          onClick={() => sync.mutate(true)}
        >
          Simuler
        </button>
        <button
          type="button"
          disabled={disabled}
          className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50"
          onClick={() => sync.mutate(false)}
        >
          Synchroniser
        </button>
      </div>
    </section>
  );
}

/** Connecteurs ScoDoc des départements dirigés ; rafraîchi tant qu'une synchronisation tourne. */
export function ScoDocCard() {
  const connectors = useV1ConnectorsList({
    query: {
      refetchInterval: (query) => (query.state.data?.some((c) => c.last_run?.status === "running") ? 2000 : false),
    },
  });
  return (
    <>
      {(connectors.data ?? []).map((c) => (
        <ConnectorSection key={c.uuid} connector={c} />
      ))}
    </>
  );
}
