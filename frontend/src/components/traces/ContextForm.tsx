import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import { getV1TracesRetrieveQueryKey, v1TracesPartialUpdate } from "../../lib/api/generated/endpoints/v1/v1";
import type { Trace, TraceContext } from "../../lib/api/generated/model";
import { apiErrorMessages } from "../../lib/situations";
import { CONTEXT_QUESTIONS } from "../../lib/traces";

/** Contextualisation d'une trace : qui, quand, quoi, où. Lecture seule sans droit de modifier. */
export function ContextForm({ trace, onSaved }: { trace: Trace; onSaved?: () => void }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [values, setValues] = useState<TraceContext>({ ...trace.contextualization });
  const [saved, setSaved] = useState(false);

  const save = useMutation({
    mutationFn: () => v1TracesPartialUpdate(trace.uuid, { contextualization: values }),
    onSuccess: (updated) => {
      queryClient.setQueryData(getV1TracesRetrieveQueryKey(trace.uuid), updated);
      setValues({ ...updated.contextualization }); // valeurs nettoyées par le serveur
      setSaved(true);
      onSaved?.();
    },
  });

  if (!trace.can_edit) {
    return (
      <dl className="space-y-2">
        {CONTEXT_QUESTIONS.map((q) => (
          <div key={q.key}>
            <dt className="font-semibold">{q.label}</dt>
            <dd className="whitespace-pre-line">{trace.contextualization[q.key] || "—"}</dd>
          </div>
        ))}
      </dl>
    );
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
      className="space-y-3"
    >
      {CONTEXT_QUESTIONS.map((q) => (
        <div key={q.key} className="flex flex-col">
          <label htmlFor={`${id}-${q.key}`} className="font-semibold">
            {q.label}
          </label>
          <p id={`${id}-${q.key}-aide`} className="text-sm text-slate-600">
            {q.hint}
          </p>
          <textarea
            id={`${id}-${q.key}`}
            aria-describedby={`${id}-${q.key}-aide`}
            rows={2}
            className="rounded border border-slate-300 px-2 py-1"
            value={values[q.key] ?? ""}
            onChange={(e) => {
              setValues({ ...values, [q.key]: e.target.value });
              setSaved(false);
            }}
          />
        </div>
      ))}
      {save.isError && <p role="alert">{apiErrorMessages(save.error).join(" ")}</p>}
      {saved && <p role="status">Contextualisation enregistrée.</p>}
      <button type="submit" disabled={save.isPending} className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50">
        Enregistrer la contextualisation
      </button>
    </form>
  );
}
