import { Link } from "react-router";

import { PortfolioCards } from "../components/pae/PortfolioCards";
import { TraceDepositButton } from "../components/traces/TraceDepositForm";
import { TraceList } from "../components/traces/TraceList";
import { useMe } from "../hooks/useMe";
import { usePageTitle } from "../hooks/usePageTitle";
import { useV1HealthRetrieve, useV1PortfoliosList, useV1TracesList } from "../lib/api/generated/endpoints/v1/v1";

const LATEST = 4;

/** Accueil : l'étudiant dépose et retrouve son PAÉ ; l'équipe accède à ses espaces. */
export default function HomePage() {
  usePageTitle("Accueil");
  const { me, hasRole, followsRegressions } = useMe();

  return (
    <section aria-labelledby="titre-accueil" className="space-y-8">
      <div className="space-y-2">
        <h1 id="titre-accueil" className="text-4xl font-bold">
          {me?.first_name ? `Bonjour ${me.first_name}` : "Jalonia"}
        </h1>
        <p className="max-w-2xl text-lg text-slate-700">
          {me?.is_student
            ? "Déposez vos traces au fil des séances, puis faites-en des preuves dans votre PAÉ."
            : "La plateforme de la démarche PAÉ et de l'approche par compétences."}
        </p>
      </div>
      {me?.is_student && <StudentHome student={me.uuid} />}
      {me && !me.is_student && (
        <nav aria-label="Mes espaces">
          <ul className="grid gap-3 sm:grid-cols-3">
            <Shortcut to="/situations" title="Situations" text="SAÉ, stages et projets : évaluer, suivre les dépôts." />
            {hasRole && <Shortcut to="/etudiants" title="Étudiants" text="Promotions, groupes, PAÉ des étudiants suivis." />}
            {followsRegressions && <Shortcut to="/regressions" title="Régressions" text="AC redescendus après un acquis, à trancher." />}
            <Shortcut to="/mes-groupes" title="Mes groupes" text="Les groupes de TD ou de TP que vous suivez." />
            <Shortcut to="/referentiel" title="Référentiel" text="Compétences, niveaux, AC et composantes essentielles." />
          </ul>
        </nav>
      )}
      <ApiStatus />
    </section>
  );
}

function StudentHome({ student }: { student: string }) {
  const portfolios = useV1PortfoliosList();
  const traces = useV1TracesList({ student });
  const latest = (traces.data?.results ?? []).slice(0, LATEST);
  return (
    <>
      <div className="flex flex-wrap items-center gap-4">
        <TraceDepositButton />
        <Link to="/bibliotheque" className="font-medium text-vernis underline underline-offset-2">
          Toutes mes traces
        </Link>
      </div>
      <section aria-labelledby="titre-mes-pae" className="space-y-3">
        <h2 id="titre-mes-pae" className="text-2xl font-semibold">
          Mon PAÉ
        </h2>
        {portfolios.data ? (
          <PortfolioCards portfolios={portfolios.data.results} empty="Aucune compétence n'est ouverte : vous n'avez pas d'inscription active." />
        ) : (
          <p role="status">Chargement…</p>
        )}
      </section>
      <section aria-labelledby="titre-dernieres" className="space-y-3">
        <h2 id="titre-dernieres" className="text-2xl font-semibold">
          Dernières traces
        </h2>
        {traces.data ? <TraceList traces={latest} show="situation" empty="Pas encore de trace : déposez la première." /> : <p role="status">Chargement…</p>}
      </section>
    </>
  );
}

function Shortcut({ to, title, text }: { to: string; title: string; text: string }) {
  return (
    <li className="rounded-md border border-trait bg-white p-4">
      <Link to={to} className="font-display text-xl font-semibold text-vernis underline decoration-trait underline-offset-4 hover:decoration-vernis">
        {title}
      </Link>
      <p className="mt-1 text-sm text-slate-700">{text}</p>
    </li>
  );
}

function ApiStatus() {
  const { data, isPending, isError } = useV1HealthRetrieve();
  let status = "vérification…";
  if (isError) status = "injoignable";
  else if (!isPending) status = data?.database === "ok" ? "disponible" : "dégradée";
  return (
    <p role="status" className="border-t border-trait pt-4 text-sm text-slate-600">
      État de l'API : {status}
    </p>
  );
}
