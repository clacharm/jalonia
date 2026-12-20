import { zodResolver } from "@hookform/resolvers/zod";
import { useId } from "react";
import { Controller, useForm, useWatch } from "react-hook-form";

import type { Semester, Situation } from "../../lib/api/generated/model";
import { situationSchema, type SituationFormValues } from "../../lib/situationForm";
import { INSTITUTIONAL_KINDS, KIND_LABELS, latestSemester, levelOfSemester } from "../../lib/situations";
import { AudiencePicker } from "./AudiencePicker";
import { OutcomePicker } from "./OutcomePicker";
import { ProfessionalSituationPicker } from "./ProfessionalSituationPicker";

type Props = {
  personal: boolean;
  /** Semestres visibles : choix du semestre (institutionnelle) ou inscription en cours (personnelle). */
  semesters: readonly Semester[];
  initial?: Situation;
  submitLabel: string;
  errors: string[];
  pending: boolean;
  onSubmit: (values: SituationFormValues) => void;
  onCancel: () => void;
};

export function SituationForm({ personal, semesters, initial, submitLabel, errors, pending, onSubmit, onCancel }: Props) {
  const id = useId();
  const form = useForm<SituationFormValues>({
    resolver: zodResolver(situationSchema),
    defaultValues: {
      kind: initial?.kind === "personal" || personal ? "personal" : ((initial?.kind as SituationFormValues["kind"]) ?? "sae"),
      semester: initial?.semester ?? "",
      title: initial?.title ?? "",
      description: initial?.description ?? "",
      starts_on: initial?.starts_on ?? "",
      ends_on: initial?.ends_on ?? "",
      targeted_outcomes: initial?.targeted_outcomes ?? [],
      professional_situations: initial?.professional_situations ?? [],
      audience_groups: initial?.audience?.groups.map((g) => g.uuid) ?? [],
      audience_students: initial?.audience?.students.map((s) => s.uuid) ?? [],
    },
  });
  const { register, handleSubmit, control, formState } = form;
  const semester = useWatch({ control, name: "semester" });
  const chosen = personal ? latestSemester(semesters) : semesters.find((s) => s.uuid === semester);
  const fieldError = (name: keyof SituationFormValues) => formState.errors[name]?.message;

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-3 rounded border border-slate-200 p-4">
      {!personal && (
        <div className="flex flex-wrap gap-4">
          <div className="flex flex-col">
            <label htmlFor={`${id}-semester`}>Semestre</label>
            <select id={`${id}-semester`} className="rounded border border-slate-300 px-2 py-1" {...register("semester")}>
              <option value="">Choisir…</option>
              {semesters.map((s) => (
                <option key={s.uuid} value={s.uuid}>
                  {s.department} · S{s.number} · {s.academic_year}
                </option>
              ))}
            </select>
            {fieldError("semester") && <p className="text-sm text-red-800">{fieldError("semester")}</p>}
          </div>
          <div className="flex flex-col">
            <label htmlFor={`${id}-kind`}>Type</label>
            <select id={`${id}-kind`} className="rounded border border-slate-300 px-2 py-1" {...register("kind")}>
              {INSTITUTIONAL_KINDS.map((k) => (
                <option key={k} value={k}>
                  {KIND_LABELS[k]}
                </option>
              ))}
            </select>
          </div>
        </div>
      )}
      <div className="flex flex-col">
        <label htmlFor={`${id}-title`}>Titre</label>
        <input id={`${id}-title`} className="rounded border border-slate-300 px-2 py-1" {...register("title")} />
        {fieldError("title") && <p className="text-sm text-red-800">{fieldError("title")}</p>}
      </div>
      <div className="flex flex-col">
        <label htmlFor={`${id}-description`}>{personal ? "Contexte" : "Description"}</label>
        <textarea
          id={`${id}-description`}
          rows={3}
          className="rounded border border-slate-300 px-2 py-1"
          {...register("description")}
        />
      </div>
      <div className="flex flex-wrap gap-4">
        <div className="flex flex-col">
          <label htmlFor={`${id}-start`}>Début</label>
          <input id={`${id}-start`} type="date" className="rounded border border-slate-300 px-2 py-1" {...register("starts_on")} />
        </div>
        <div className="flex flex-col">
          <label htmlFor={`${id}-end`}>Fin</label>
          <input id={`${id}-end`} type="date" className="rounded border border-slate-300 px-2 py-1" {...register("ends_on")} />
          {fieldError("ends_on") && <p className="text-sm text-red-800">{fieldError("ends_on")}</p>}
        </div>
      </div>
      <fieldset>
        <legend className="font-semibold">{personal ? "AC que je pense mobiliser" : "AC visés"}</legend>
        <Controller
          control={control}
          name="targeted_outcomes"
          render={({ field }) => (
            <OutcomePicker
              programme={chosen?.programme ?? ""}
              level={chosen ? levelOfSemester(chosen.number) : 1}
              value={field.value}
              onChange={field.onChange}
            />
          )}
        />
      </fieldset>
      {!personal && (
        <fieldset>
          <legend className="font-semibold">Situations professionnelles</legend>
          <Controller
            control={control}
            name="professional_situations"
            render={({ field }) => (
              <ProfessionalSituationPicker programme={chosen?.programme ?? ""} value={field.value} onChange={field.onChange} />
            )}
          />
        </fieldset>
      )}
      {!personal && (
        <fieldset>
          <legend className="font-semibold">Public</legend>
          <Controller
            control={control}
            name="audience_groups"
            render={({ field: groups }) => (
              <Controller
                control={control}
                name="audience_students"
                render={({ field: students }) => (
                  <AudiencePicker
                    semester={chosen}
                    groups={groups.value}
                    students={students.value}
                    onGroupsChange={groups.onChange}
                    onStudentsChange={students.onChange}
                  />
                )}
              />
            )}
          />
        </fieldset>
      )}
      {errors.length > 0 && (
        <ul role="alert" className="list-inside list-disc text-red-800">
          {errors.map((e) => (
            <li key={e}>{e}</li>
          ))}
        </ul>
      )}
      <div className="flex gap-3">
        <button type="submit" disabled={pending} className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50">
          {submitLabel}
        </button>
        <button type="button" onClick={onCancel} className="rounded border border-slate-300 px-3 py-1.5">
          Annuler
        </button>
      </div>
    </form>
  );
}
