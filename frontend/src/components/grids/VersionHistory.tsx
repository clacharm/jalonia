import { Link } from "react-router";

import { useV1GridVersionsRetrieve } from "../../lib/api/generated/endpoints/v1/v1";
import type { Grid, GridContent, TraceOwner } from "../../lib/api/generated/model";
import { diffVersions, type ChangeKind } from "../../lib/grids";
import { formatDate } from "../../lib/traces";

function name(person: TraceOwner | null): string {
  return person ? `${person.first_name} ${person.last_name}` : "Jalonia";
}

/** L'historique des versions, de la plus récente à la plus ancienne ; chacune s'ouvre en lecture. */
export function VersionHistory({ grid, selected }: { grid: Grid; selected: string | undefined }) {
  const versions = [...grid.versions].reverse();
  return (
    <nav aria-labelledby="titre-historique">
      <h2 id="titre-historique" className="mb-2 font-display text-lg font-semibold text-encre">
        Historique des versions
      </h2>
      <ol className="space-y-1">
        {versions.map((v) => {
          const current = v.uuid === selected;
          const draft = v.published_at === null;
          return (
            <li key={v.uuid}>
              <Link
                to={`?version=${v.uuid}`}
                aria-current={current ? "page" : undefined}
                className={`grid grid-cols-[3rem_1fr] gap-x-2 rounded-md border px-2 py-2 hover:border-vernis ${
                  current ? "border-vernis bg-vernis-soft" : "border-transparent"
                }`}
              >
                <span
                  className={`row-span-2 self-start rounded border text-center font-display text-lg font-bold ${
                    draft ? "border-dashed border-slate-400 text-slate-600" : "border-vernis text-vernis"
                  }`}
                >
                  v{v.number}
                </span>
                <span className="text-sm">
                  {draft ? (
                    <strong className="font-semibold text-niveau-encours">Brouillon</strong>
                  ) : (
                    <>
                      Publiée le {formatDate(v.published_at as string)}
                      <span className="text-slate-600"> par {name(v.published_by ?? v.created_by)}</span>
                    </>
                  )}
                </span>
                <span className="text-sm text-slate-700">{v.note || <span className="text-slate-400">Sans note</span>}</span>
              </Link>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

const KIND_LABELS: Record<ChangeKind, string> = { added: "Ajout", removed: "Retrait", changed: "Modifié" };
const KIND_STYLES: Record<ChangeKind, string> = {
  added: "text-niveau-acquis",
  removed: "text-niveau-nacq",
  changed: "text-niveau-encours",
};

/** Ce qui change par rapport à la version précédente. */
export function VersionChanges({ previous, content, number }: { previous: string; content: GridContent; number: number }) {
  const before = useV1GridVersionsRetrieve(previous);
  if (!before.data) return <p role="status">Chargement des différences…</p>;
  const changes = diffVersions(before.data.content, content);
  return (
    <section aria-labelledby="titre-changements" className="rounded-md border border-trait bg-white p-3">
      <h3 id="titre-changements" className="font-semibold">
        Ce qui change depuis la version {number - 1}
      </h3>
      {changes.length === 0 ? (
        <p className="text-sm text-slate-600">Aucun changement de contenu.</p>
      ) : (
        <ul className="mt-1 space-y-1 text-sm">
          {changes.map((c) => (
            <li key={`${c.kind}-${c.subject}`}>
              <span className={`font-semibold ${KIND_STYLES[c.kind]}`}>{KIND_LABELS[c.kind]}</span> {c.subject}
              {c.details.length > 0 && <span className="text-slate-700"> : {c.details.join(" ; ")}</span>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
