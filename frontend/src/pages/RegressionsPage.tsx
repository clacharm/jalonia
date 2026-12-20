import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";
import { Link } from "react-router";

import { useMe } from "../hooks/useMe";
import { usePageTitle } from "../hooks/usePageTitle";
import { useV1RegressionsList, v1RegressionsDecideCreate } from "../lib/api/generated/endpoints/v1/v1";
import type { Regression, RegressionVerdictEnum } from "../lib/api/generated/model";
import { LEVEL_LABELS } from "../lib/assessment";
import { apiErrorMessages } from "../lib/situations";
import { formatDate } from "../lib/traces";

/** Décision du responsable de la compétence : maintenir la régression, ou l'annuler (le niveau validé reste). */
function DecisionForm({ regression }: { regression: Regression }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [verdict, setVerdict] = useState<RegressionVerdictEnum | "">("");
  const [note, setNote] = useState("");
  const decide = useMutation({
    mutationFn: () => v1RegressionsDecideCreate(regression.id, { decision: verdict as RegressionVerdictEnum, note }),
    onSuccess: () => void queryClient.invalidateQueries(),
  });
  return (
    <form
      className="space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        decide.mutate();
      }}
    >
      <fieldset className="flex flex-wrap gap-4">
        <legend className="sr-only">Décision sur {regression.outcome.code}</legend>
        <label className="flex items-center gap-1">
          <input type="radio" name={`${id}-verdict`} checked={verdict === "upheld"} onChange={() => setVerdict("upheld")} />
          Maintenir la régression
        </label>
        <label className="flex items-center gap-1">
          <input type="radio" name={`${id}-verdict`} checked={verdict === "overruled"} onChange={() => setVerdict("overruled")} />
          Annuler la régression (le niveau {LEVEL_LABELS[regression.regression_from].toLowerCase()} est rétabli)
        </label>
      </fieldset>
      <label className="flex flex-col">
        <span className="text-sm">Motif {verdict === "overruled" ? "(obligatoire)" : "(facultatif)"}</span>
        <textarea rows={2} className="rounded border border-slate-300 px-2 py-1" value={note} onChange={(e) => setNote(e.target.value)} />
      </label>
      {decide.isError && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(decide.error).join(" ")}
        </p>
      )}
      <button type="submit" disabled={verdict === "" || (verdict === "overruled" && note.trim() === "") || decide.isPending} className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50">
        Enregistrer la décision
      </button>
      <p className="text-sm text-slate-600">La décision est définitive ; l'étudiant et les évaluateurs la voient.</p>
    </form>
  );
}

function RegressionCard({ regression: r }: { regression: Regression }) {
  return (
    <li className="space-y-2 rounded border border-slate-200 p-3">
      <p>
        <span className="font-semibold">{r.outcome.code}</span> {r.outcome.text}{" "}
        <span className="text-slate-600">({r.competence})</span>
      </p>
      <p className="text-sm">
        <Link to={`/etudiants/${r.student.uuid}`} className="text-jalonia-700 underline">
          {r.student.first_name} {r.student.last_name}
        </Link>{" "}
        : {LEVEL_LABELS[r.regression_from]} → <strong>{LEVEL_LABELS[r.level]}</strong>
        {r.situation && `, ${r.situation.title}`}, publiée le {formatDate(r.published_at)} par{" "}
        {r.assessors.map((a) => `${a.first_name} ${a.last_name}`).join(", ")}
      </p>
      <p className="whitespace-pre-line text-sm">Commentaire de l'évaluateur : {r.comment || "—"}</p>
      {r.regression_decision === "pending" ? (
        r.can_decide ? (
          <DecisionForm regression={r} />
        ) : (
          <p className="text-sm text-slate-600">En attente de la décision du responsable de la compétence.</p>
        )
      ) : (
        <p className="text-sm">
          {r.regression_decision === "upheld" ? "Maintenue" : "Annulée"}
          {r.decided_by && ` par ${r.decided_by.first_name} ${r.decided_by.last_name}`}
          {r.regression_decided_at && ` le ${formatDate(r.regression_decided_at)}`}
          {r.regression_note && ` : ${r.regression_note}`}
        </p>
      )}
    </li>
  );
}

/** Régressions publiées : à trancher par le responsable de la compétence ; le directeur les suit. */
/** Régressions : pour les responsables de compétence (qui les tranchent) et la direction des études. */
export default function RegressionsPage() {
  usePageTitle("Régressions");
  const { me, followsRegressions } = useMe();
  if (me && !followsRegressions)
    return <p>Cette page est réservée aux responsables de compétence et à la direction des études.</p>;
  if (!me) return <p role="status">Chargement…</p>;
  return <RegressionLists />;
}

function RegressionLists() {
  const pending = useV1RegressionsList({ pending: true });
  const decided = useV1RegressionsList({ pending: false });
  if (!pending.data || !decided.data) return <p role="status">Chargement…</p>;
  return (
    <article aria-labelledby="titre-regressions" className="space-y-6">
      <h1 id="titre-regressions" className="text-2xl font-bold">
        Régressions
      </h1>
      <p className="text-slate-700">
        Un AC déjà validé a été évalué plus bas. Le responsable de la compétence maintient la régression, ou l'annule :
        le niveau validé est alors rétabli.
      </p>
      <section aria-labelledby="titre-a-trancher" className="space-y-2">
        <h2 id="titre-a-trancher" className="text-lg font-semibold">
          À trancher ({pending.data.count})
        </h2>
        {pending.data.results.length === 0 ? (
          <p className="text-slate-600">Aucune régression en attente.</p>
        ) : (
          <ul className="space-y-3">
            {pending.data.results.map((r) => (
              <RegressionCard key={r.id} regression={r} />
            ))}
          </ul>
        )}
      </section>
      {decided.data.results.length > 0 && (
        <section aria-labelledby="titre-tranchees" className="space-y-2">
          <h2 id="titre-tranchees" className="text-lg font-semibold">
            Tranchées
          </h2>
          <ul className="space-y-3">
            {decided.data.results.map((r) => (
              <RegressionCard key={r.id} regression={r} />
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
