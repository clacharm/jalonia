import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import {
  getV1ProofsRetrieveQueryKey,
  useV1ProofsHistoryList,
  v1ProofsReviewCreate,
  v1ProofsRevokeCreate,
  v1ProofsSubmitCreate,
  v1ProofsWithdrawCreate,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { Proof, ProofHistoryEntry, ProofReviewDecisionEnum, ProofSnapshot } from "../../lib/api/generated/model";
import { PROOF_EVENT_LABELS, PROVE_QUESTIONS } from "../../lib/pae";
import { apiErrorMessages } from "../../lib/situations";
import { formatDate } from "../../lib/traces";
import { ProofStateBadge } from "./ProofStateBadge";

const person = (p: { first_name: string; last_name: string }) => `${p.first_name} ${p.last_name}`;

/** Ce que dit l'état de la preuve, à l'étudiant ou à l'équipe. */
function StateMessage({ proof: p }: { proof: Proof }) {
  const last = p.events.at(-1);
  const own = p.can_submit || p.can_withdraw || p.can_edit;
  switch (p.state) {
    case "draft":
      return own ? (
        <p>Quand la preuve est complète, soumettez-la : un enseignant d'une SAÉ dont viennent ses traces l'examinera.</p>
      ) : (
        <p>L'étudiant n'a pas encore soumis cette preuve.</p>
      );
    case "submitted":
      return own ? (
        <p>En cours d'examen : elle n'est plus modifiable. Vous pouvez retirer la soumission tant qu'elle n'est pas examinée.</p>
      ) : (
        <p>Soumise{last ? ` le ${formatDate(last.created_at)}` : ""}, en attente d'examen.</p>
      );
    case "rework":
      return (
        <div>
          <p>
            {last?.kind === "revoked" ? "Dévalidée" : "Renvoyée à retravailler"}
            {last ? ` par ${person(last.actor)} le ${formatDate(last.created_at)}` : ""}
            {own && " : modifiez-la, puis soumettez-la à nouveau."}
          </p>
          {last?.comment && <blockquote className="mt-1 border-l-2 border-amber-300 pl-3 italic">{last.comment}</blockquote>}
        </div>
      );
    case "validated":
      return (
        <div>
          <p>Validée{last ? ` par ${person(last.actor)} le ${formatDate(last.created_at)}` : ""}.</p>
          {last?.comment && <blockquote className="mt-1 border-l-2 border-green-300 pl-3 italic">{last.comment}</blockquote>}
        </div>
      );
  }
}

/** Décision d'un enseignant d'une SAÉ des traces : valider, ou renvoyer avec un motif. */
function ReviewForm({ proof }: { proof: Proof }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [decision, setDecision] = useState<ProofReviewDecisionEnum | "">("");
  const [comment, setComment] = useState("");
  const review = useMutation({
    mutationFn: () => v1ProofsReviewCreate(proof.uuid, { decision: decision as ProofReviewDecisionEnum, comment }),
    onSuccess: (updated) => {
      queryClient.setQueryData(getV1ProofsRetrieveQueryKey(proof.uuid), updated);
      void queryClient.invalidateQueries();
    },
  });
  const missingReason = decision === "rework" && comment.trim() === "";
  return (
    <form
      aria-labelledby={`${id}-titre`}
      className="space-y-2 rounded-md border border-vernis bg-white p-4"
      onSubmit={(e) => {
        e.preventDefault();
        review.mutate();
      }}
    >
      <h3 id={`${id}-titre`} className="font-semibold">
        Examiner la preuve
      </h3>
      <fieldset className="flex flex-wrap gap-4">
        <legend className="sr-only">Décision</legend>
        <label className="flex items-center gap-1">
          <input type="radio" name={`${id}-decision`} checked={decision === "validated"} onChange={() => setDecision("validated")} />
          Valider
        </label>
        <label className="flex items-center gap-1">
          <input type="radio" name={`${id}-decision`} checked={decision === "rework"} onChange={() => setDecision("rework")} />
          À retravailler
        </label>
      </fieldset>
      <label className="flex flex-col">
        <span className="text-sm">
          {decision === "rework" ? "Ce qu'il faut retravailler (obligatoire)" : "Commentaire pour l'étudiant (facultatif)"}
        </span>
        <textarea rows={3} className="rounded border border-slate-300 px-2 py-1" value={comment} onChange={(e) => setComment(e.target.value)} />
      </label>
      {review.isError && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(review.error).join(" ")}
        </p>
      )}
      <button type="submit" disabled={decision === "" || missingReason || review.isPending} className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50">
        Enregistrer la décision
      </button>
    </form>
  );
}

/** Dévalider une preuve validée : un motif obligatoire, la preuve repasse « à retravailler ». */
function RevokeForm({ proof }: { proof: Proof }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const [comment, setComment] = useState("");
  const revoke = useMutation({
    mutationFn: () => v1ProofsRevokeCreate(proof.uuid, { comment }),
    onSuccess: (updated) => {
      queryClient.setQueryData(getV1ProofsRetrieveQueryKey(proof.uuid), updated);
      void queryClient.invalidateQueries();
    },
  });
  if (!open) {
    return (
      <button type="button" className="rounded border border-slate-300 px-3 py-1.5" onClick={() => setOpen(true)}>
        Dévalider la preuve
      </button>
    );
  }
  return (
    <form
      aria-labelledby={`${id}-titre`}
      className="space-y-2 rounded-md border border-amber-400 bg-white p-4"
      onSubmit={(e) => {
        e.preventDefault();
        revoke.mutate();
      }}
    >
      <h3 id={`${id}-titre`} className="font-semibold">
        Dévalider la preuve
      </h3>
      <p className="text-sm text-slate-700">Elle repasse « à retravailler » : l'étudiant la reprend, puis la soumet à nouveau. La validation reste dans l'historique.</p>
      <label className="flex flex-col">
        <span className="text-sm">Pourquoi (obligatoire)</span>
        <textarea rows={3} className="rounded border border-slate-300 px-2 py-1" value={comment} onChange={(e) => setComment(e.target.value)} />
      </label>
      {revoke.isError && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(revoke.error).join(" ")}
        </p>
      )}
      <div className="flex gap-3">
        <button type="submit" disabled={comment.trim() === "" || revoke.isPending} className="rounded bg-amber-700 px-3 py-1.5 text-white disabled:opacity-50">
          Dévalider
        </button>
        <button type="button" className="underline" onClick={() => setOpen(false)}>
          Annuler
        </button>
      </div>
    </form>
  );
}

/** La preuve telle qu'elle a été soumise. */
function Snapshot({ snapshot: s }: { snapshot: ProofSnapshot }) {
  return (
    <div className="mt-2 space-y-2 rounded border border-trait bg-papier p-3 text-sm">
      <p className="font-semibold">{s.title}</p>
      <p>AC : {s.outcomes.map((o) => o.code).join(", ") || "aucun"}</p>
      {s.components.length > 0 && <p>CE cités : {s.components.map((c) => c.code).join(", ")}</p>}
      <ol className="list-inside list-decimal">
        {s.traces.map((t) => (
          <li key={t.uuid}>
            {t.title} <span className="text-slate-600">({t.situation}, {formatDate(t.captured_at)})</span>
          </li>
        ))}
      </ol>
      <dl className="space-y-1">
        {PROVE_QUESTIONS.map((q) => (
          <div key={q.key}>
            <dt className="font-medium">{q.label}</dt>
            <dd className="whitespace-pre-line">{s.analysis[q.key] || "—"}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function HistoryEntry({ entry: e }: { entry: ProofHistoryEntry }) {
  return (
    <li className="border-l-2 border-trait pl-3">
      <p>
        <span className="font-medium">{PROOF_EVENT_LABELS[e.kind]}</span>{" "}
        <span className="text-slate-600">
          le {formatDate(e.created_at)} par {person(e.actor)}
        </span>
      </p>
      {e.comment && <p className="whitespace-pre-line italic">{e.comment}</p>}
      {e.snapshot && (
        <details>
          <summary className="cursor-pointer text-sm text-vernis underline underline-offset-2">Voir la version soumise</summary>
          <Snapshot snapshot={e.snapshot} />
        </details>
      )}
    </li>
  );
}

/** Le circuit d'une preuve : état, soumission ou retrait par l'étudiant, examen par l'équipe, historique. */
export function ProofWorkflow({ proof: p }: { proof: Proof }) {
  const id = useId();
  const queryClient = useQueryClient();
  const history = useV1ProofsHistoryList(p.uuid, { query: { enabled: p.events.length > 0 } });
  const done = (updated: Proof) => {
    queryClient.setQueryData(getV1ProofsRetrieveQueryKey(p.uuid), updated);
    void queryClient.invalidateQueries();
  };
  const submit = useMutation({ mutationFn: () => v1ProofsSubmitCreate(p.uuid), onSuccess: done });
  const withdraw = useMutation({ mutationFn: () => v1ProofsWithdrawCreate(p.uuid), onSuccess: done });
  const failed = submit.error ?? withdraw.error;
  const incomplete = p.status !== "complete";

  return (
    <section aria-labelledby={`${id}-titre`} className="space-y-3">
      <h2 id={`${id}-titre`} className="flex items-center gap-2 text-lg font-semibold">
        Examen <ProofStateBadge state={p.state} />
      </h2>
      <StateMessage proof={p} />
      {p.can_submit && (
        <div className="space-y-1">
          <button
            type="button"
            className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50"
            disabled={incomplete || submit.isPending}
            aria-describedby={incomplete ? `${id}-incomplete` : undefined}
            onClick={() => submit.mutate()}
          >
            {p.state === "rework" ? "Soumettre à nouveau" : "Soumettre la preuve"}
          </button>
          {incomplete && (
            <p id={`${id}-incomplete`} className="text-sm text-slate-600">
              Pour la soumettre : des traces toutes contextualisées, au moins un AC et les trois réponses, enregistrés.
            </p>
          )}
        </div>
      )}
      {p.can_withdraw && (
        <button type="button" className="rounded border border-slate-300 px-3 py-1.5 disabled:opacity-50" disabled={withdraw.isPending} onClick={() => withdraw.mutate()}>
          Retirer la soumission
        </button>
      )}
      {failed && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(failed).join(" ")}
        </p>
      )}
      {p.can_review && <ReviewForm proof={p} />}
      {p.can_revoke && <RevokeForm proof={p} />}
      {p.events.length > 0 && (
        <div className="space-y-2">
          <h3 className="font-semibold">Historique</h3>
          {history.isError && <p role="alert">Impossible de charger l'historique.</p>}
          {history.data ? (
            <ol className="space-y-2">
              {history.data.map((e) => (
                <HistoryEntry key={e.uuid} entry={e} />
              ))}
            </ol>
          ) : (
            !history.isError && <p role="status">Chargement de l'historique…</p>
          )}
        </div>
      )}
    </section>
  );
}
