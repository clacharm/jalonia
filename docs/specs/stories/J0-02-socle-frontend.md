# Story J0-02 : Socle du front React

**Estimation** : S
**Dépendances** : J0-01 (schéma OpenAPI)

## Contexte architectural

Le front est une SPA React 19 + TypeScript strict + Vite, servie en
production par Nginx sur le même domaine que l'API. Plus tard (J2), ce sera
une PWA. Les appels HTTP passent **uniquement** par un client généré par
**orval** depuis le schéma drf-spectacular. La connexion repose sur la
session Django (cookie HttpOnly) et le CSRF, sans jeton JWT.

- **Module concerné** : `frontend/`
- **Patterns à suivre** : conventions frontend
  (`src/{components,pages,hooks,stores,lib}`, TanStack Query avec
  `staleTime` à 5 min et `retry` à 1, pages en `React.lazy`)
- **Points d'intégration** : `/api/schema/` (J0-01), `/api/v1/me` (J0-04)

## Fichiers concernés

| Fichier | Action | Description |
|---|---|---|
| `frontend/package.json`, `package-lock.json` | CRÉER | |
| `frontend/vite.config.ts` | CRÉER | Port **5175**, proxy `/api` et `/auth` vers `localhost:8030`, `@tailwindcss/vite` |
| `frontend/tsconfig*.json` | CRÉER | `strict`, `noUncheckedIndexedAccess` |
| `frontend/eslint.config.js` | CRÉER | ESLint « flat », react-hooks, react-refresh, **jsx-a11y** |
| `frontend/orval.config.ts` | CRÉER | Génère `src/lib/api/` depuis `../openapi.yaml` |
| `frontend/src/lib/http.ts` | CRÉER | Axios : `withCredentials`, `xsrfCookieName: "csrftoken"`, `xsrfHeaderName: "X-CSRFToken"`, redirection 401 → `/auth/login?next=` |
| `frontend/src/{main,App,router}.tsx` | CRÉER | React Router (7 à la création, 8 depuis le 2026-12-10), QueryClient, lazy loading |
| `frontend/src/pages/{HomePage,NotFoundPage}.tsx` | CRÉER | En français |
| `frontend/src/components/layout/AppShell.tsx` | CRÉER | Lien d'évitement, `<main id="contenu">` |
| `frontend/src/index.css` | CRÉER | Tailwind 4 |
| `frontend/src/**/*.test.tsx`, `vitest.config.ts` | CRÉER | Vitest + Testing Library |
| `scripts/export-openapi.sh` | CRÉER | `manage.py spectacular --file openapi.yaml`, puis `npm run gen:api` |
| `openapi.yaml` | CRÉER | Schéma versionné |
| `.pre-commit-config.yaml` | MODIFIER | Hook ESLint local sur `frontend/` |

## Implémentation

### Étape 1 : création et dépendances

Vite (template `react-ts`), puis `react-router`, `@tanstack/react-query`,
`axios`, `zustand`, `react-aria-components`, `tailwindcss`,
`@tailwindcss/vite`, `react-hook-form`, `zod`, `@hookform/resolvers`. En
développement : `orval`, `vitest`, `jsdom`, `@testing-library/react`,
`@testing-library/user-event`, `eslint-plugin-jsx-a11y`. Vérifier les
licences.

### Étape 2 : client API généré

- orval en mode `react-query`, avec un `mutator` qui utilise
  `src/lib/http.ts`.
- Script `npm run gen:api`. Le client généré est commité, pour que la CI
  détecte une dérive.

### Étape 3 : coquille

- `AppShell` : lien « Aller au contenu », `lang="fr"`, titre de page par
  route.
- `HomePage` : « Jalonia » et état de `/api/v1/health` (hook généré).

## Tests requis

| Test | Description |
|---|---|
| `test_accueil_affiche_le_titre` | La page d'accueil affiche « Jalonia » |
| `test_lien_evitement_present` | Le lien d'évitement cible `#contenu` |
| `test_http_redirige_sur_401` | Une réponse 401 redirige vers `/auth/login?next=…` |
| `test_page_introuvable` | Une route inconnue affiche la page 404 |

## Critères Done

- [ ] `npm run lint`, `typecheck`, `test` et `build` passent
- [ ] `npm run dev` affiche l'accueil avec l'état de l'API (proxy vers 8030)
- [ ] Aucun appel HTTP en dehors de `src/lib/api` et `src/lib/http.ts`
- [ ] Aucune clé ni URL sensible dans le code front : tout ce qui est dans
      le bundle est public

## Notes

- Le cookie `csrftoken` est lisible par le JavaScript (valeur par défaut de
  Django) ; le cookie de session reste HttpOnly.
- Les variables `VITE_*` finissent dans le bundle public : **n'y mettre
  aucun secret**.
