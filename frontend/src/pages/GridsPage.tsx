import { useState } from "react";
import { Link } from "react-router";

import { NewGridForm } from "../components/grids/NewGridForm";
import { useMe } from "../hooks/useMe";
import { usePageTitle } from "../hooks/usePageTitle";
import { useV1GridsList } from "../lib/api/generated/endpoints/v1/v1";
import type { Grid } from "../lib/api/generated/model";
import { currentNumber } from "../lib/grids";
import { BUTTON_PRIMARY } from "../lib/ui";

function state(grid: Grid): string {
  const current = currentNumber(grid);
  const draft = grid.versions.find((v) => v.uuid === grid.draft_version);
  if (current === undefined) return "Brouillon, jamais publiée";
  return draft ? `Version ${current}, version ${draft.number} en brouillon` : `Version ${current}`;
}

function GridRow({ grid }: { grid: Grid }) {
  return (
    <li className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-t border-trait py-3">
      <span>
        <Link to={`/grilles/${grid.uuid}`} className="font-semibold text-vernis underline underline-offset-2">
          {grid.title}
        </Link>
        {grid.is_default && <span className="ml-2 rounded bg-vernis-soft px-1.5 py-0.5 text-xs text-vernis">Par défaut</span>}
        <span className="block text-sm text-slate-600">
          {grid.situation_detail && `${grid.situation_detail.title}. `}
          {grid.author ? `Par ${grid.author.first_name} ${grid.author.last_name}` : "Livrée avec Jalonia"}
          {grid.derived_from && `, d'après « ${grid.derived_from.title} » v${grid.derived_from.number}`}
        </span>
      </span>
      <span className="text-sm text-slate-700">{state(grid)}</span>
    </li>
  );
}

/** Les grilles d'évaluation : celles du département, et celles dérivées pour une SAÉ. */
/** Grilles d'évaluation : réservées aux rôles qui les lisent et les créent (pas aux étudiants). */
export default function GridsPage() {
  usePageTitle("Grilles d'évaluation");
  const { me, writesGrids } = useMe();
  if (me && !writesGrids) return <p>Cette page est réservée aux enseignants.</p>;
  if (!me) return <p role="status">Chargement…</p>;
  return <GridList />;
}

function GridList() {
  const grids = useV1GridsList();
  const [creating, setCreating] = useState(false);
  if (grids.isError) return <p role="alert">Impossible de charger les grilles.</p>;
  if (!grids.data) return <p role="status">Chargement des grilles…</p>;
  const department = grids.data.filter((g) => g.situation === null);
  const situation = grids.data.filter((g) => g.situation !== null);
  return (
    <article aria-labelledby="titre-grilles" className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div className="space-y-1">
          <h1 id="titre-grilles" className="font-display text-2xl font-bold">
            Grilles d'évaluation
          </h1>
          <p className="max-w-prose text-slate-700">
            Une grille évolue par versions. Une version publiée ne change plus : une évaluation garde la version qui a
            servi, et l'historique montre ce qui a changé d'une version à l'autre.
          </p>
        </div>
        {!creating && (
          <button type="button" className={BUTTON_PRIMARY} onClick={() => setCreating(true)}>
            Nouvelle grille
          </button>
        )}
      </header>
      {creating && <NewGridForm grids={grids.data} onClose={() => setCreating(false)} />}
      <section aria-labelledby="titre-grilles-dept">
        <h2 id="titre-grilles-dept" className="mb-1 font-display text-lg font-semibold">
          Grilles du département
        </h2>
        <ul>
          {department.map((g) => (
            <GridRow key={g.uuid} grid={g} />
          ))}
        </ul>
      </section>
      <section aria-labelledby="titre-grilles-sae">
        <h2 id="titre-grilles-sae" className="mb-1 font-display text-lg font-semibold">
          Grilles de SAÉ
        </h2>
        {situation.length === 0 ? (
          <p className="text-slate-600">
            Aucune grille de SAÉ. Ouvrez une grille du département et choisissez « Dériver pour une SAÉ » pour l'adapter.
          </p>
        ) : (
          <ul>
            {situation.map((g) => (
              <GridRow key={g.uuid} grid={g} />
            ))}
          </ul>
        )}
      </section>
    </article>
  );
}
