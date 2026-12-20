import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useId, useRef, useState } from "react";

import { apiErrorMessages } from "../../lib/situations";

/** Champ d'un formulaire du référentiel. */
export type Field = {
  name: string;
  label: string;
  multiline?: boolean;
  number?: boolean;
  required?: boolean;
  options?: { value: string; label: string }[];
};

export type Values = Record<string, string | number | null>;

/** Erreurs de l'API, affichées sous le formulaire. */
function Errors({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <ul role="alert" className="text-sm text-red-800">
      {apiErrorMessages(error).map((m) => (
        <li key={m}>{m}</li>
      ))}
    </ul>
  );
}

/** Enregistre puis recharge le référentiel. */
function useSave<T>(fn: (values: T) => Promise<unknown>, onDone: () => void) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: async () => {
      await queryClient.invalidateQueries();
      onDone();
    },
  });
}

function ElementForm({
  fields,
  initial,
  submitLabel,
  pending,
  error,
  onSubmit,
  onCancel,
}: {
  fields: Field[];
  initial: Values;
  submitLabel: string;
  pending: boolean;
  error: unknown;
  onSubmit: (values: Values) => void;
  onCancel: () => void;
}) {
  const id = useId();
  const first = useRef<HTMLInputElement & HTMLTextAreaElement & HTMLSelectElement>(null);
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(fields.map((f) => [f.name, initial[f.name] == null ? "" : String(initial[f.name])])),
  );
  useEffect(() => first.current?.focus(), []);

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit(
      Object.fromEntries(
        fields.map((f) => {
          const raw = (values[f.name] ?? "").trim();
          if (f.number) return [f.name, raw === "" ? null : Number(raw)];
          if (f.options) return [f.name, raw === "" ? null : raw];
          return [f.name, raw];
        }),
      ),
    );
  }

  return (
    <form onSubmit={submit} className="mt-2 space-y-2 rounded border border-jalonia-200 bg-jalonia-50 p-3 text-sm">
      {fields.map((f, i) => {
        const fieldId = `${id}-${f.name}`;
        const common = {
          id: fieldId,
          value: values[f.name],
          required: f.required ?? !f.options,
          ref: i === 0 ? first : undefined,
          onChange: (e: { target: { value: string } }) => setValues((v) => ({ ...v, [f.name]: e.target.value })),
          className: "w-full rounded border border-slate-300 px-2 py-1",
        };
        return (
          <div key={f.name}>
            <label htmlFor={fieldId} className="block font-medium">
              {f.label}
            </label>
            {f.options ? (
              <select {...common}>
                {f.options.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            ) : f.multiline ? (
              <textarea {...common} rows={2} />
            ) : (
              <input {...common} type={f.number ? "number" : "text"} />
            )}
          </div>
        );
      })}
      <Errors error={error} />
      <div className="flex gap-2">
        <button type="submit" disabled={pending} className="rounded bg-jalonia-700 px-3 py-1 font-medium text-white disabled:opacity-50">
          {submitLabel}
        </button>
        <button type="button" onClick={onCancel} className="rounded border border-slate-300 px-3 py-1">
          Annuler
        </button>
      </div>
    </form>
  );
}

const LINK = "text-sm text-jalonia-700 underline hover:text-jalonia-900";

/** « Ajouter … » : ouvre un formulaire de création. */
export function AddElement({
  label,
  fields,
  initial = {},
  onCreate,
}: {
  label: string;
  fields: Field[];
  initial?: Values;
  onCreate: (values: Values) => Promise<unknown>;
}) {
  const [open, setOpen] = useState(false);
  const save = useSave(onCreate, () => setOpen(false));
  if (!open) {
    return (
      <button type="button" className={`${LINK} mt-1 block`} onClick={() => setOpen(true)}>
        {label}
      </button>
    );
  }
  return (
    <ElementForm
      fields={fields}
      initial={initial}
      submitLabel="Ajouter"
      pending={save.isPending}
      error={save.error}
      onSubmit={(values) => save.mutate(values)}
      onCancel={() => setOpen(false)}
    />
  );
}

/**
 * « Modifier » et, pour un ajout local, « Supprimer » (confirmation dans la page, sans boîte de dialogue).
 * Le refus de l'API (élément relié, élément national) est affiché tel quel.
 */
export function ElementControls({
  name,
  fields,
  initial,
  local,
  onSave,
  onDelete,
}: {
  name: string;
  fields: Field[];
  initial: Values;
  local: boolean;
  onSave: (values: Values) => Promise<unknown>;
  onDelete: () => Promise<unknown>;
}) {
  const [mode, setMode] = useState<"idle" | "edit" | "delete">("idle");
  const save = useSave(onSave, () => setMode("idle"));
  const remove = useSave(onDelete, () => setMode("idle"));

  if (mode === "edit") {
    return (
      <ElementForm
        fields={fields}
        initial={initial}
        submitLabel="Enregistrer"
        pending={save.isPending}
        error={save.error}
        onSubmit={(values) => save.mutate(values)}
        onCancel={() => setMode("idle")}
      />
    );
  }
  return (
    <div className="ml-2 inline-flex flex-wrap items-center gap-2">
      <button type="button" className={LINK} aria-label={`Modifier ${name}`} onClick={() => setMode("edit")}>
        Modifier
      </button>
      {local && mode === "idle" && (
        <button type="button" className={LINK} aria-label={`Supprimer ${name}`} onClick={() => setMode("delete")}>
          Supprimer
        </button>
      )}
      {mode === "delete" && (
        <span role="group" aria-label={`Supprimer ${name} ?`} className="inline-flex gap-2">
          <button
            type="button"
            disabled={remove.isPending}
            className="rounded bg-red-700 px-2 py-0.5 text-xs font-medium text-white"
            onClick={() => remove.mutate(undefined)}
          >
            Confirmer la suppression
          </button>
          <button type="button" className="rounded border border-slate-300 px-2 py-0.5 text-xs" onClick={() => setMode("idle")}>
            Annuler
          </button>
        </span>
      )}
      <Errors error={remove.error} />
    </div>
  );
}
