import { useId } from "react";

import type { FinalBlock, FinalPart } from "../../lib/api/generated/model";
import { LEVEL_LABELS } from "../../lib/assessment";
import { CRITERIA } from "../../lib/finals";
import { BlockContent } from "./FinalBlockView";

/**
 * Une partie du PAÉ final en vue jury : AC par AC avec les preuves qui les couvrent, preuves numérotées,
 * synthèse selon les 5 critères dans l'ordre du PN, puis compléments. Le serveur calcule la vue (`part.jury`)
 * ; elle désigne les blocs de la partie par leur identifiant.
 */
export function JuryPartView({ part, atSubmission }: { part: FinalPart; atSubmission: boolean }) {
  const id = useId();
  const byId = new Map(part.blocks.map((b) => [b.id, b]));
  const pick = (ids: readonly number[]) => ids.map((i) => byId.get(i)).filter((b): b is FinalBlock => Boolean(b));
  const proofs = pick(part.jury.proofs);
  const rank = new Map(part.jury.proofs.map((b, i) => [b, i + 1]));
  const covering = new Map(part.jury.outcomes.map((o) => [o.code, o.proofs]));
  const complements = pick(part.jury.complements);
  const heading = `Compétence ${part.competence.number} : ${part.competence.short_name}`;

  return (
    <section aria-labelledby={`${id}-titre`} className="space-y-4 border-t border-trait pt-4">
      <header>
        <h3 id={`${id}-titre`} className="font-display text-xl font-semibold">
          {heading}
        </h3>
        <p className="text-sm text-slate-600">{part.competence.name}</p>
      </header>

      <section aria-label={`Apprentissages critiques, ${heading}`} className="space-y-2">
        <h4 className="font-semibold">Apprentissages critiques</h4>
        <p className="text-sm">
          {part.jury.covered} AC sur {part.outcomes.length} couverts par une preuve.
        </p>
        {part.outcomes.length > 0 && (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-trait text-slate-600">
              <tr>
                <th scope="col" className="py-1 pr-2 font-medium">
                  AC
                </th>
                <th scope="col" className="py-1 pr-2 font-medium">
                  Énoncé
                </th>
                <th scope="col" className="py-1 pr-2 font-medium">
                  {atSubmission ? "État à la remise" : "Dernier état publié"}
                </th>
                <th scope="col" className="py-1 font-medium">
                  Preuves
                </th>
              </tr>
            </thead>
            <tbody>
              {part.outcomes.map((o) => {
                const ids = covering.get(o.code) ?? [];
                return (
                  <tr key={o.code} className="border-b border-trait/60 align-top">
                    <th scope="row" className="py-1 pr-2 font-medium">
                      {o.code}
                    </th>
                    <td className="py-1 pr-2">{o.text}</td>
                    <td className="py-1 pr-2">{o.current ? LEVEL_LABELS[o.current as keyof typeof LEVEL_LABELS] : "pas encore évalué"}</td>
                    <td className="py-1">
                      {ids.length > 0 ? ids.map((b) => `P${rank.get(b)}`).join(", ") : <span className="font-medium text-amber-800">Aucune preuve</span>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </section>

      <section aria-label={`Preuves, ${heading}`} className="space-y-2">
        <h4 className="font-semibold">Preuves</h4>
        {proofs.length === 0 ? (
          <p className="text-sm text-slate-600">Aucune preuve dans le document.</p>
        ) : (
          <ul className="space-y-4">
            {proofs.map((b) => (
              <li key={b.id} className="space-y-1">
                <p className="text-sm font-semibold text-vernis">P{rank.get(b.id)}</p>
                <BlockContent block={b} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-label={`Synthèse selon les 5 critères, ${heading}`} className="space-y-3">
        <h4 className="font-semibold">Synthèse selon les 5 critères</h4>
        <dl className="space-y-2">
          {part.jury.criteria.map(({ criterion, block }) => {
            const answer = block === null ? undefined : byId.get(block);
            return (
              <div key={criterion}>
                <dt className="font-medium">{CRITERIA.find((c) => c.key === criterion)?.label}</dt>
                <dd className={answer ? "whitespace-pre-line" : "text-sm font-medium text-amber-800"}>{answer ? answer.text : "Non rédigé."}</dd>
              </div>
            );
          })}
        </dl>
      </section>

      {complements.length > 0 && (
        <section aria-label={`Compléments, ${heading}`} className="space-y-2">
          <h4 className="font-semibold">Compléments</h4>
          <ul className="space-y-4">
            {complements.map((b) => (
              <li key={b.id}>
                <BlockContent block={b} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </section>
  );
}
