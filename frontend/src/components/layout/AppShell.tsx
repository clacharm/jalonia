import { Suspense } from "react";
import { Link, NavLink, Outlet } from "react-router";

import { useMe } from "../../hooks/useMe";
import { ProofsLink } from "./ProofsLink";
import { RegressionsLink } from "./RegressionsLink";

const NAV_LINK = ({ isActive }: { isActive: boolean }) =>
  `block border-b-2 py-3 ${isActive ? "border-vernis font-semibold text-vernis" : "border-transparent text-encre hover:border-trait"}`;

/** Marque : quatre crans montants, la jauge des niveaux d'acquisition. */
function Mark() {
  return (
    <span aria-hidden="true" className="inline-flex items-end gap-[2px]">
      {[6, 9, 12, 15].map((h) => (
        <span key={h} className="w-[4px] rounded-[1px] bg-vernis" style={{ height: h }} />
      ))}
    </span>
  );
}

/** Coquille de l'application : lien d'évitement, en-tête, contenu principal. */
export function AppShell() {
  const { me, hasRole, followsPresentations, followsRegressions, writesGrids } = useMe();
  return (
    <div className="min-h-screen">
      <a
        href="#contenu"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:rounded focus:bg-white focus:px-3 focus:py-2 focus:shadow"
      >
        Aller au contenu
      </a>
      <header className="border-b border-trait bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-8 px-4">
          <Link to="/" className="flex items-center gap-2 py-3 font-display text-xl font-bold text-encre">
            <Mark />
            Jalonia
          </Link>
          <nav aria-label="Navigation principale" className="overflow-x-auto">
            <ul className="flex gap-5 whitespace-nowrap">
              <li>
                <NavLink to="/referentiel" className={NAV_LINK}>
                  Référentiel
                </NavLink>
              </li>
              <li>
                <NavLink to="/situations" className={NAV_LINK}>
                  Situations
                </NavLink>
              </li>
              {me?.is_student && (
                <li>
                  <NavLink to="/bibliotheque" className={NAV_LINK}>
                    Bibliothèque
                  </NavLink>
                </li>
              )}
              {me?.is_student && (
                <li>
                  <NavLink to="/pae" className={NAV_LINK}>
                    Mon PAÉ
                  </NavLink>
                </li>
              )}
              {me?.is_student && (
                <li>
                  <NavLink to="/progression" className={NAV_LINK}>
                    Ma progression
                  </NavLink>
                </li>
              )}
              {hasRole && (
                <li>
                  <NavLink to="/etudiants" className={NAV_LINK}>
                    Étudiants
                  </NavLink>
                </li>
              )}
              {me?.is_student && (
                <li>
                  <NavLink to="/pae-final" className={NAV_LINK}>
                    PAÉ final
                  </NavLink>
                </li>
              )}
              {me?.is_student && (
                <li>
                  <NavLink to="/portfolio-entreprise" className={NAV_LINK}>
                    Portfolio entreprise
                  </NavLink>
                </li>
              )}
              {hasRole && (
                <li>
                  <ProofsLink className={NAV_LINK} />
                </li>
              )}
              {hasRole && (
                <li>
                  <NavLink to="/pae-final" className={NAV_LINK}>
                    PAÉ finaux
                  </NavLink>
                </li>
              )}
              {followsPresentations && (
                <li>
                  <NavLink to="/portfolio-entreprise" className={NAV_LINK}>
                    Portfolios entreprise
                  </NavLink>
                </li>
              )}
              {writesGrids && (
                <li>
                  <NavLink to="/grilles" className={NAV_LINK}>
                    Grilles
                  </NavLink>
                </li>
              )}
              {followsRegressions && (
                <li className="py-3">
                  <RegressionsLink />
                </li>
              )}
            </ul>
          </nav>
          {me && (
            <p className="ml-auto flex items-center gap-3 py-2 text-sm text-slate-700">
              <span>
                {me.first_name} {me.last_name}
              </span>
              {hasRole && (
                <NavLink to="/mes-groupes" className={({ isActive }) => (isActive ? "font-semibold text-vernis" : "text-vernis underline underline-offset-2")}>
                  Mes groupes
                </NavLink>
              )}
              {me.dev_login && (
                <a href="/auth/dev/" className="rounded border border-amber-500 bg-amber-50 px-2 py-0.5 text-amber-900 underline">
                  Changer de compte (dév.)
                </a>
              )}
            </p>
          )}
        </div>
      </header>
      <main id="contenu" tabIndex={-1} className="mx-auto max-w-5xl px-4 py-8 focus:outline-none">
        <Suspense fallback={<p role="status">Chargement…</p>}>
          <Outlet />
        </Suspense>
      </main>
    </div>
  );
}
