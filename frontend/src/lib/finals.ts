import type { FinalCriterionEnum, FinalPortfolioStateEnum, FinalRosterEntryStatusEnum, TemplateEnum, TemplatesEnum } from "./api/generated/model";

export const STATE_LABELS: Record<FinalPortfolioStateEnum | FinalRosterEntryStatusEnum, string> = {
  not_started: "Pas commencé",
  draft: "En cours",
  submitted: "Remis",
};

/** « 15/01/2027 à 23:59 » */
export function formatDeadline(iso: string): string {
  const d = new Date(iso);
  return `${d.toLocaleDateString("fr-FR")} à ${d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}`;
}

/** Une date du sélecteur (AAAA-MM-JJ) devient une échéance en fin de journée, heure locale. */
export function endOfDay(day: string): string {
  return new Date(`${day}T23:59:00`).toISOString();
}

/** Les 5 critères du PN, avec la question qui guide la synthèse. */
export const CRITERIA: readonly { key: FinalCriterionEnum; label: string; prompt: string }[] = [
  { key: "result", label: "Résultat", prompt: "Qu'avez-vous produit ou obtenu ? Appuyez-vous sur vos preuves." },
  { key: "approach", label: "Démarche", prompt: "Comment avez-vous procédé, étape par étape ?" },
  { key: "justification", label: "Justification", prompt: "Pourquoi ces choix ? Sur quelles connaissances vous êtes-vous appuyé ?" },
  { key: "critical", label: "Retour critique", prompt: "Avec le recul, qu'est-ce qui a marché, qu'est-ce qui n'a pas marché, et pourquoi ?" },
  { key: "adaptation", label: "Capacité d'adaptation", prompt: "Comment avez-vous fait face aux imprévus ? Que feriez-vous dans une autre situation ?" },
];

export const CRITERION_LABELS = Object.fromEntries(CRITERIA.map((c) => [c.key, c.label])) as Record<FinalCriterionEnum, string>;

export const TEMPLATE_LABELS: Record<TemplateEnum, string> = {
  guided: "Document guidé",
  free: "Document libre",
};

export const TEMPLATES_LABELS: Record<TemplatesEnum, string> = {
  guided: "Document guidé imposé",
  free: "Document libre imposé",
  choice: "Au choix de l'étudiant",
};

/** Jour (AAAA-MM-JJ, heure locale) d'une échéance, pour pré-remplir un sélecteur de date. */
export function dayOf(iso: string): string {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}
