import { useState } from "react";
import { Link, useParams } from "react-router";

import { OutcomeProgress } from "../components/assessment/OutcomeProgress";
import { AddProof } from "../components/pae/AddProof";
import { PdfExport } from "../components/pae/PdfExport";
import { PortfolioTimeline } from "../components/pae/PortfolioTimeline";
import { ProofList } from "../components/pae/ProofList";
import { usePageTitle } from "../hooks/usePageTitle";
import { useMe } from "../hooks/useMe";
import { useV1PortfoliosRetrieve, useV1ProofsList } from "../lib/api/generated/endpoints/v1/v1";
import { httpStatus } from "../lib/http";
import { toggle } from "../lib/pae";

/** Un PAÉ : AC ouverts et preuves ; l'étudiant y ajoute des preuves. */
export default function PortfolioPage() {
  const { uuid = "" } = useParams();
  const { me } = useMe();
  const portfolio = useV1PortfoliosRetrieve(uuid);
  const proofs = useV1ProofsList({ portfolio: uuid });
  const [chosen, setChosen] = useState<string[]>([]);
  const p = portfolio.data;
  usePageTitle(p ? `PAÉ ${p.competence.short_name}` : "PAÉ");

  if (portfolio.isError) {
    return (
      <p role="alert">
        {httpStatus(portfolio.error) === 404 ? "Ce PAÉ n'existe pas ou ne vous est pas accessible." : "Impossible de charger le PAÉ."}
      </p>
    );
  }
  if (!p) return <p role="status">Chargement du PAÉ…</p>;
  const own = p.student.uuid === me?.uuid;

  return (
    <article aria-labelledby="titre-portfolio" className="space-y-6">
      <p>
        <Link to={own ? "/pae" : `/etudiants/${p.student.uuid}`} className="text-sm underline">
          ← {own ? "Mon PAÉ" : `${p.student.first_name} ${p.student.last_name}`}
        </Link>
      </p>
      <h1 id="titre-portfolio" className="text-2xl font-bold">
        PAÉ {p.competence.short_name}
        {!own && ` — ${p.student.first_name} ${p.student.last_name}`}
      </h1>
      <p className="text-slate-700">
        {p.competence.name} · niveau {p.level}
      </p>
      <p className="flex flex-wrap items-center gap-3 text-sm">
        <span className="font-semibold">Exporter ce PAÉ :</span>
        <a href={`/api/v1/portfolios/${p.uuid}/export/?as=html`} download className="text-jalonia-700 underline">
          page web (HTML)
        </a>
        <a href={`/api/v1/portfolios/${p.uuid}/export/?as=markdown`} download className="text-jalonia-700 underline">
          texte (Markdown)
        </a>
        <PdfExport url={`/api/v1/portfolios/${p.uuid}/export/`} />
      </p>

      <section aria-labelledby="titre-ac" className="space-y-2">
        <h2 id="titre-ac" className="text-lg font-semibold">
          Apprentissages critiques ({p.proven_outcome_count} / {p.outcome_count} prouvés)
        </h2>
        <ul className="space-y-2">
          {p.outcomes.map((o) => (
            <OutcomeProgress
              key={o.uuid}
              outcome={o}
              editable={p.can_edit}
              selection={p.can_edit ? { chosen, toggle: (t) => setChosen((c) => toggle(c, t)) } : undefined}
            />
          ))}
        </ul>
      </section>

      <section aria-labelledby="titre-frise" className="space-y-2">
        <h2 id="titre-frise" className="text-lg font-semibold">
          Frise
        </h2>
        <PortfolioTimeline outcomes={p.outcomes} />
      </section>

      <section aria-labelledby="titre-preuves" className="space-y-3">
        <h2 id="titre-preuves" className="text-lg font-semibold">
          Preuves
        </h2>
        {p.can_edit && <AddProof portfolio={p.uuid} student={p.student.uuid} outcomes={p.outcomes} chosen={chosen} onChange={setChosen} />}
        {proofs.isError && <p>Impossible de charger les preuves.</p>}
        {proofs.data && <ProofList proofs={proofs.data.results} empty="Aucune preuve pour l'instant." />}
      </section>

      {chosen.length > 0 && (
        <p role="status" className="sticky bottom-4 mx-auto flex w-fit items-center gap-3 rounded-full bg-encre px-4 py-2 text-sm text-white shadow-lg">
          {chosen.length} trace{chosen.length > 1 ? "s" : ""} choisie{chosen.length > 1 ? "s" : ""}
          <a href="#nouvelle-preuve" className="font-semibold underline underline-offset-2">
            Composer la preuve
          </a>
          <button type="button" className="text-white/80 underline underline-offset-2" onClick={() => setChosen([])}>
            Tout décocher
          </button>
        </p>
      )}
    </article>
  );
}
