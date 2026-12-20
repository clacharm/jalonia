import { useEffect } from "react";

/** Met à jour le titre de l'onglet (RGAA : un titre pertinent par page). */
export function usePageTitle(title: string): void {
  useEffect(() => {
    document.title = title ? `${title} · Jalonia` : "Jalonia";
  }, [title]);
}
