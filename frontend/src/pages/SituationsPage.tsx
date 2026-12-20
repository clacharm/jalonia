import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useNavigate } from "react-router";

import { SituationForm } from "../components/situations/SituationForm";
import { toPayload, type SituationFormValues } from "../lib/situationForm";
import { SituationList } from "../components/situations/SituationList";
import { useMe } from "../hooks/useMe";
import { usePageTitle } from "../hooks/usePageTitle";
import {
  getV1SituationsListQueryKey,
  useV1SemestersList,
  useV1SituationsList,
  v1SituationsCreate,
} from "../lib/api/generated/endpoints/v1/v1";
import { apiErrorMessages } from "../lib/situations";

export default function SituationsPage() {
  usePageTitle("Situations");
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { me, directorOf } = useMe();
  const situations = useV1SituationsList();
  const semesters = useV1SemestersList();
  const [creating, setCreating] = useState(false);

  const create = useMutation({
    mutationFn: (values: SituationFormValues) => v1SituationsCreate(toPayload(values)),
    onSuccess: (created) => {
      void queryClient.invalidateQueries({ queryKey: getV1SituationsListQueryKey() });
      void navigate(`/situations/${created.uuid}`);
    },
  });

  if (situations.isError) return <p role="alert">Impossible de charger les situations.</p>;
  if (!situations.data || !me) return <p role="status">Chargement des situations…</p>;

  const all = situations.data.results;
  const institutional = all.filter((s) => s.origin === "institutional");
  const mine = all.filter((s) => s.origin === "personal" && s.owner?.uuid === me.uuid);
  const followed = all.filter((s) => s.origin === "personal" && s.owner?.uuid !== me.uuid);
  const directorSemesters = (semesters.data?.results ?? []).filter((s) => directorOf.includes(s.department));
  const canCreate = me.is_student || directorSemesters.length > 0;

  return (
    <section aria-labelledby="titre-situations" className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 id="titre-situations" className="text-2xl font-bold">
          Situations
        </h1>
        {canCreate && !creating && (
          <button type="button" className="rounded bg-jalonia-700 px-3 py-1.5 text-white" onClick={() => setCreating(true)}>
            {me.is_student ? "Nouvelle situation personnelle" : "Nouvelle situation"}
          </button>
        )}
      </div>

      {creating && (
        <SituationForm
          personal={me.is_student}
          semesters={me.is_student ? (semesters.data?.results ?? []) : directorSemesters}
          submitLabel="Créer la situation"
          errors={create.isError ? apiErrorMessages(create.error) : []}
          pending={create.isPending}
          onSubmit={(values) => create.mutate(values)}
          onCancel={() => {
            setCreating(false);
            create.reset();
          }}
        />
      )}

      <section aria-labelledby="titre-institutionnelles" className="space-y-2">
        <h2 id="titre-institutionnelles" className="text-lg font-semibold">
          {me.is_student ? "Situations de mes semestres" : "Situations de l'équipe"}
        </h2>
        <SituationList situations={institutional} empty="Aucune situation pour l'instant." />
      </section>

      {me.is_student && (
        <section aria-labelledby="titre-personnelles" className="space-y-2">
          <h2 id="titre-personnelles" className="text-lg font-semibold">
            Mes situations personnelles
          </h2>
          <SituationList
            situations={mine}
            empty="Stage d'été, bénévolat, projet personnel… Déclarez-les pour y rattacher vos traces."
          />
        </section>
      )}

      {followed.length > 0 && (
        <section aria-labelledby="titre-suivies" className="space-y-2">
          <h2 id="titre-suivies" className="text-lg font-semibold">
            Situations personnelles de mes étudiants
          </h2>
          <SituationList situations={followed} empty="" />
        </section>
      )}
    </section>
  );
}
