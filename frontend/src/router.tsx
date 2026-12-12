import { lazy, Suspense } from "react";
import { createBrowserRouter, type RouteObject } from "react-router";

import { AppShell } from "./components/layout/AppShell";

const HomePage = lazy(() => import("./pages/HomePage"));
const NotFoundPage = lazy(() => import("./pages/NotFoundPage"));
const MyGroupsPage = lazy(() => import("./pages/MyGroupsPage"));
const ReferentialPage = lazy(() => import("./pages/ReferentialPage"));
const StudentsPage = lazy(() => import("./pages/StudentsPage"));
const StudentPage = lazy(() => import("./pages/StudentPage"));
const PaePage = lazy(() => import("./pages/PaePage"));
const PortfolioPage = lazy(() => import("./pages/PortfolioPage"));
const ProofPage = lazy(() => import("./pages/ProofPage"));
const ProofReviewPage = lazy(() => import("./pages/ProofReviewPage"));
const AssessmentPage = lazy(() => import("./pages/AssessmentPage"));
const LogbookPage = lazy(() => import("./pages/LogbookPage"));
const RegressionsPage = lazy(() => import("./pages/RegressionsPage"));
const SituationsPage = lazy(() => import("./pages/SituationsPage"));
const SituationPage = lazy(() => import("./pages/SituationPage"));
const LibraryPage = lazy(() => import("./pages/LibraryPage"));
const TracePage = lazy(() => import("./pages/TracePage"));
const GridsPage = lazy(() => import("./pages/GridsPage"));
const GridPage = lazy(() => import("./pages/GridPage"));
const ProgressionPage = lazy(() => import("./pages/ProgressionPage"));
const FinalsPage = lazy(() => import("./pages/FinalsPage"));
const FinalPage = lazy(() => import("./pages/FinalPage"));
const PresentationsPage = lazy(() => import("./pages/PresentationsPage"));
const PresentationPage = lazy(() => import("./pages/PresentationPage"));
const SharedPresentationPage = lazy(() => import("./pages/SharedPresentationPage"));

export const routes: RouteObject[] = [
  // Lien de partage : lu sans compte, donc hors de la coquille (qui demande l'utilisateur connecté).
  {
    path: "/partage/:token",
    element: (
      <Suspense fallback={<p role="status">Chargement…</p>}>
        <SharedPresentationPage />
      </Suspense>
    ),
  },
  {
    path: "/",
    element: <AppShell />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "referentiel", element: <ReferentialPage /> },
      { path: "etudiants", element: <StudentsPage /> },
      { path: "etudiants/:uuid", element: <StudentPage /> },
      { path: "etudiants/:uuid/progression", element: <ProgressionPage /> },
      { path: "mes-groupes", element: <MyGroupsPage /> },
      { path: "pae", element: <PaePage /> },
      { path: "pae/:uuid", element: <PortfolioPage /> },
      { path: "progression", element: <ProgressionPage /> },
      { path: "pae-final", element: <FinalsPage /> },
      { path: "pae-final/:uuid", element: <FinalPage /> },
      { path: "portfolio-entreprise", element: <PresentationsPage /> },
      { path: "portfolio-entreprise/:uuid", element: <PresentationPage /> },
      { path: "preuves/:uuid", element: <ProofPage /> },
      { path: "preuves-a-examiner", element: <ProofReviewPage /> },
      { path: "situations/:uuid/evaluations/:student", element: <AssessmentPage /> },
      { path: "situations/:uuid/carnets/:student", element: <LogbookPage /> },
      { path: "regressions", element: <RegressionsPage /> },
      { path: "grilles", element: <GridsPage /> },
      { path: "grilles/:uuid", element: <GridPage /> },
      { path: "situations", element: <SituationsPage /> },
      { path: "situations/:uuid", element: <SituationPage /> },
      { path: "bibliotheque", element: <LibraryPage /> },
      { path: "traces/:uuid", element: <TracePage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];

export const router = createBrowserRouter(routes);
