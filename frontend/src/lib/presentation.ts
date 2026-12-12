import type { PresentationTemplateEnum } from "./api/generated/model";

/** Modèles de sortie du portfolio entreprise (spécification G8). */
export const TEMPLATE_LABELS: Record<PresentationTemplateEnum, string> = {
  document: "Portfolio complet",
  profile: "Profil de compétences",
};

export const TEMPLATES = Object.keys(TEMPLATE_LABELS) as PresentationTemplateEnum[];
