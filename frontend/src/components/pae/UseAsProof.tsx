import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";
import { Link, useNavigate } from "react-router";

import { useV1PortfoliosList, v1ProofsCreate } from "../../lib/api/generated/endpoints/v1/v1";
import type { Trace } from "../../lib/api/generated/model";
import { apiErrorMessages } from "../../lib/situations";

/** Sur la page d'une trace : où elle sert de preuve, et l'utiliser dans un autre PAÉ. */
export function UseAsProof({ trace }: { trace: Trace }) {
  const id = useId();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const portfolios = useV1PortfoliosList(undefined, { query: { enabled: trace.can_edit } });
  const [portfolio, setPortfolio] = useState("");

  const create = useMutation({
    mutationFn: () => v1ProofsCreate({ portfolio, traces: [trace.uuid] }),
    onSuccess: (proof) => {
      void queryClient.invalidateQueries();
      void navigate(`/preuves/${proof.uuid}`);
    },
  });

  return (
    <section aria-labelledby={`${id}-titre`} className="space-y-2">
      <h2 id={`${id}-titre`} className="text-lg font-semibold">
        Preuves
      </h2>
      {trace.uses.length > 0 ? (
        <ul className="list-inside list-disc">
          {trace.uses.map((u) => (
            <li key={u.proof}>
              <Link to={`/preuves/${u.proof}`} className="text-jalonia-700 underline">
                Preuve dans le PAÉ {u.competence}
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-slate-600">Cette trace ne sert encore de preuve dans aucun PAÉ.</p>
      )}
      {trace.can_edit && portfolios.data && portfolios.data.results.length > 0 && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (portfolio) create.mutate();
          }}
          className="flex flex-wrap items-end gap-3"
        >
          <div className="flex flex-col">
            <label htmlFor={`${id}-pae`}>Utiliser comme preuve dans le PAÉ</label>
            <select id={`${id}-pae`} className="rounded border border-slate-300 px-2 py-1" value={portfolio} onChange={(e) => setPortfolio(e.target.value)}>
              <option value="">— Choisir une compétence —</option>
              {portfolios.data.results.map((p) => (
                <option key={p.uuid} value={p.uuid}>
                  {p.competence.short_name}
                </option>
              ))}
            </select>
          </div>
          <button type="submit" disabled={!portfolio || create.isPending} className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50">
            Utiliser comme preuve
          </button>
          {create.isError && (
            <p role="alert" className="w-full text-red-800">
              {apiErrorMessages(create.error).join(" ")}
            </p>
          )}
        </form>
      )}
    </section>
  );
}
