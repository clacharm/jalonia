import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";
import { Link, useNavigate } from "react-router";

import { SoftSkillGrid } from "../components/presentation/SoftSkillGrid";
import { useMe } from "../hooks/useMe";
import { usePageTitle } from "../hooks/usePageTitle";
import { useV1PresentationsList, v1PresentationsCreate } from "../lib/api/generated/endpoints/v1/v1";
import { apiErrorMessages } from "../lib/situations";
import { BUTTON_PRIMARY, INPUT } from "../lib/ui";

function NewPresentation() {
  const id = useId();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [title, setTitle] = useState("");
  const create = useMutation({
    mutationFn: () => v1PresentationsCreate({ title }),
    onSuccess: (created) => {
      void queryClient.invalidateQueries();
      void navigate(`/portfolio-entreprise/${created.uuid}`);
    },
  });
  return (
    <form
      aria-label="Nouveau portfolio entreprise"
      className="flex flex-wrap items-end gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutate();
      }}
    >
      <label className="flex flex-col text-sm" htmlFor={`${id}-titre`}>
        Titre (ex. Candidature alternance)
        <input id={`${id}-titre`} className={INPUT} value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} />
      </label>
      <button type="submit" className={BUTTON_PRIMARY} disabled={!title.trim() || create.isPending}>
        Créer
      </button>
      {create.error && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(create.error).join(" ")}
        </p>
      )}
    </form>
  );
}

/** Portfolios entreprise : l'étudiant compose les siens à partir de ses preuves validées ; l'équipe qui le suit les lit. */
export default function PresentationsPage() {
  const { me, directorOf } = useMe();
  const student = Boolean(me?.is_student);
  const list = useV1PresentationsList();
  usePageTitle(student ? "Mon portfolio entreprise" : "Portfolios entreprise");
  return (
    <section aria-labelledby="titre-portfolio-entreprise" className="space-y-4">
      <h1 id="titre-portfolio-entreprise" className="font-display text-2xl font-bold">
        {student ? "Mon portfolio entreprise" : "Portfolios entreprise"}
      </h1>
      <p className="max-w-prose text-slate-700">
        {student
          ? "Distinct de votre PAÉ, il s'adresse à un recruteur : choisissez vos preuves validées et reformulez-les, sans code d'AC ni nom de SAÉ. Faites-en un par candidature si besoin."
          : "Les portfolios entreprise des étudiants que vous suivez (référent PAÉ, enseignant de PPP)."}
      </p>
      {list.isError && <p role="alert">Impossible de charger les portfolios entreprise.</p>}
      {list.data?.length === 0 && <p>Aucun portfolio entreprise pour l'instant.</p>}
      {list.data && list.data.length > 0 && (
        <ul className="space-y-1">
          {list.data.map((p) => (
            <li key={p.uuid}>
              <Link to={`/portfolio-entreprise/${p.uuid}`} className="underline">
                {p.title}
              </Link>
              {!student && ` · ${p.student.first_name} ${p.student.last_name}`}
            </li>
          ))}
        </ul>
      )}
      {student && <NewPresentation />}
      {directorOf.map((code) => (
        <SoftSkillGrid key={code} code={code} />
      ))}
    </section>
  );
}
