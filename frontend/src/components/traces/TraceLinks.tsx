import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import {
  getV1TracesListQueryKey,
  getV1TracesRetrieveQueryKey,
  v1TracesPartialUpdate,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { Trace } from "../../lib/api/generated/model";
import { apiErrorMessages } from "../../lib/situations";
import type { TraceLinks as Links } from "../../lib/traces";
import { TraceLinksPicker } from "./TraceLinksPicker";

function linksOf(trace: Trace): Links {
  return {
    outcomes: trace.outcomes.map((o) => o.uuid),
    components: trace.components.map((c) => c.id),
    professional_situations: trace.professional_situations.map((p) => p.uuid),
  };
}

/** Page d'une trace : ce qu'elle montre (AC, CE, situations professionnelles), modifiable par son auteur. */
export function TraceLinks({ trace }: { trace: Trace }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [links, setLinks] = useState<Links>(() => linksOf(trace));
  const save = useMutation({
    mutationFn: () => v1TracesPartialUpdate(trace.uuid, links),
    onSuccess: (updated) => {
      queryClient.setQueryData(getV1TracesRetrieveQueryKey(trace.uuid), updated);
      void queryClient.invalidateQueries({ queryKey: getV1TracesListQueryKey() });
      setEditing(false);
    },
  });
  const empty = trace.outcomes.length + trace.components.length + trace.professional_situations.length === 0;

  return (
    <section aria-labelledby={`${id}-titre`} className="space-y-2">
      <h2 id={`${id}-titre`} className="text-lg font-semibold">
        Ce que cette trace montre
      </h2>
      {editing ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate();
          }}
          className="space-y-3"
        >
          <TraceLinksPicker value={links} onChange={setLinks} />
          {save.isError && (
            <ul role="alert" className="list-inside list-disc text-red-800">
              {apiErrorMessages(save.error).map((m) => (
                <li key={m}>{m}</li>
              ))}
            </ul>
          )}
          <div className="flex gap-3">
            <button type="submit" disabled={save.isPending} className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50">
              Enregistrer
            </button>
            <button
              type="button"
              className="rounded border border-slate-300 px-3 py-1.5"
              onClick={() => {
                setLinks(linksOf(trace));
                save.reset();
                setEditing(false);
              }}
            >
              Annuler
            </button>
          </div>
        </form>
      ) : (
        <>
          {empty ? (
            <p className="text-slate-600">Aucun AC, CE ni situation professionnelle indiqué.</p>
          ) : (
            <ul className="list-inside list-disc text-sm">
              {trace.outcomes.map((o) => (
                <li key={o.uuid}>
                  <span className="font-mono">{o.code}</span> {o.text}
                </li>
              ))}
              {trace.components.map((c) => (
                <li key={c.id}>
                  <span className="font-mono">{c.code}</span> {c.text}
                </li>
              ))}
              {trace.professional_situations.map((p) => (
                <li key={p.uuid}>
                  <span className="font-mono">{p.code}</span> {p.text}
                </li>
              ))}
            </ul>
          )}
          {trace.can_edit && (
            <button type="button" className="rounded border border-jalonia-700 px-3 py-1 text-jalonia-700" onClick={() => setEditing(true)}>
              Indiquer ce que la trace montre
            </button>
          )}
        </>
      )}
    </section>
  );
}
