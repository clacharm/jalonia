import { useV1MeRetrieve } from "../lib/api/generated/endpoints/v1/v1";
import { authorDepartments } from "../lib/grids";

/** Utilisateur connecté, avec ses rôles en vigueur. */
export function useMe() {
  const me = useV1MeRetrieve();
  const roles = me.data?.roles ?? [];
  return {
    me: me.data,
    isLoading: me.isLoading,
    hasRole: roles.length > 0,
    /** Codes des départements dont l'utilisateur est directeur des études. */
    directorOf: roles.filter((r) => r.role === "director").map((r) => r.department),
    /** Lit et crée des grilles d'évaluation : un rôle d'enseignement en vigueur. */
    writesGrids: authorDepartments(roles).size > 0,
    /** Lit les portfolios entreprise des étudiants suivis : référent PAÉ, enseignant de PPP, directeur. */
    followsPresentations: roles.some((r) => r.role === "pae_referent" || r.role === "ppp_teacher" || r.role === "director"),
    /** Voit les régressions : responsable de compétence (qui les tranche) ou directeur. */
    followsRegressions: roles.some((r) => r.role === "competence_lead" || r.role === "director"),
  };
}
