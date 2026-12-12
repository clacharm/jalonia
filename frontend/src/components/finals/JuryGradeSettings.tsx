import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import { useV1DepartmentsJuryGradeRetrieve, v1DepartmentsJuryGradeUpdate } from "../../lib/api/generated/endpoints/v1/v1";
import type { JuryGradeSetting } from "../../lib/api/generated/model";
import { apiErrorMessages } from "../../lib/situations";
import { BUTTON_PRIMARY, INPUT } from "../../lib/ui";

function Form({ code, saved }: { code: string; saved: JuryGradeSetting }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [enabled, setEnabled] = useState(saved.enabled);
  const [scale, setScale] = useState(String(saved.scale ?? 20));
  const [coefficient, setCoefficient] = useState(String(saved.coefficient ?? 1));
  const [minimum, setMinimum] = useState(saved.minimum == null ? "" : String(saved.minimum));
  const save = useMutation({
    mutationFn: () =>
      v1DepartmentsJuryGradeUpdate(code, {
        enabled,
        scale: Number(scale),
        coefficient: Number(coefficient),
        minimum: minimum.trim() === "" ? null : Number(minimum.replace(",", ".")),
      }),
    onSuccess: () => queryClient.invalidateQueries(),
  });
  return (
    <form
      aria-label={`Note du jury, ${code}`}
      className="space-y-3"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <label className="flex items-center gap-2">
        <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />
        Le jury rend une note (semestres pairs)
      </label>
      {enabled && (
        <div className="flex flex-wrap gap-4">
          <label className="flex flex-col text-sm" htmlFor={`${id}-bareme`}>
            Barème (note maximale)
            <input id={`${id}-bareme`} type="number" min={1} className={INPUT} value={scale} onChange={(e) => setScale(e.target.value)} />
          </label>
          <label className="flex flex-col text-sm" htmlFor={`${id}-coef`}>
            Coefficient
            <input id={`${id}-coef`} type="number" min={0} step="any" className={INPUT} value={coefficient} onChange={(e) => setCoefficient(e.target.value)} />
          </label>
          <label className="flex flex-col text-sm" htmlFor={`${id}-min`}>
            Note minimale (facultative)
            <input id={`${id}-min`} type="number" min={0} step="any" className={INPUT} value={minimum} onChange={(e) => setMinimum(e.target.value)} />
          </label>
        </div>
      )}
      {enabled && (
        <p className="max-w-prose text-sm text-slate-600">
          Avec une note minimale, une décision A sous ce minimum, ou NA au-dessus, affiche un avertissement au jury ; il peut tout de même publier.
        </p>
      )}
      {save.error && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(save.error).join(" ")}
        </p>
      )}
      <div className="flex items-center gap-2">
        <button type="submit" className={BUTTON_PRIMARY} disabled={save.isPending}>
          Enregistrer
        </button>
        {save.isSuccess && !save.isPending && (
          <span role="status" className="text-sm text-vernis">
            Réglage enregistré.
          </span>
        )}
      </div>
    </form>
  );
}

/** Réglage de la note du jury, par département, pour le directeur des études. */
export function JuryGradeSettings({ code }: { code: string }) {
  const setting = useV1DepartmentsJuryGradeRetrieve(code);
  return (
    <section aria-labelledby={`note-jury-${code}`} className="space-y-2 rounded-md border border-trait bg-papier p-4">
      <h2 id={`note-jury-${code}`} className="font-display text-lg font-semibold">
        Note du jury · {code}
      </h2>
      {setting.isError && <p role="alert">Impossible de charger le réglage.</p>}
      {setting.data && <Form code={code} saved={setting.data} />}
    </section>
  );
}
