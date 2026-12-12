import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import { v1PresentationsRevokeLinkCreate, v1PresentationsShareCreate } from "../../lib/api/generated/endpoints/v1/v1";
import type { CreatedShareLink, Presentation, PresentationTemplateEnum } from "../../lib/api/generated/model";
import { formatDeadline } from "../../lib/finals";
import { TEMPLATE_LABELS, TEMPLATES } from "../../lib/presentation";
import { apiErrorMessages } from "../../lib/situations";
import { BUTTON_PRIMARY, BUTTON_SECONDARY, INPUT } from "../../lib/ui";

const shareUrl = (token: string) => `${window.location.origin}/partage/${token}`;

/** Liens de lecture sans compte : créés avec une durée, révocables ; le lien complet n'est montré qu'à la création. */
export function ShareLinks({ presentation }: { presentation: Presentation }) {
  const id = useId();
  const queryClient = useQueryClient();
  const [label, setLabel] = useState("");
  const [days, setDays] = useState("30");
  const [template, setTemplate] = useState<PresentationTemplateEnum>(presentation.template ?? "document");
  const [created, setCreated] = useState<CreatedShareLink | null>(null);
  const [copied, setCopied] = useState(false);
  const share = useMutation({
    mutationFn: () => v1PresentationsShareCreate(presentation.uuid, { label, days: Number(days), template }),
    onSuccess: (link) => {
      setCreated(link);
      setCopied(false);
      setLabel("");
      void queryClient.invalidateQueries();
    },
  });
  const revoke = useMutation({
    mutationFn: (link: string) => v1PresentationsRevokeLinkCreate(presentation.uuid, { link }),
    onSuccess: () => queryClient.invalidateQueries(),
  });
  const links = presentation.links ?? [];
  const error = share.error ?? revoke.error;
  return (
    <section aria-labelledby={`${id}-titre`} className="space-y-3 rounded-md border border-trait bg-papier p-4">
      <h2 id={`${id}-titre`} className="font-display text-lg font-semibold">
        Partager avec un recruteur
      </h2>
      <p className="max-w-prose text-sm text-slate-700">
        Un lien en lecture seule, sans compte, pour une durée limitée. Il montre vos éléments dont la preuve est validée et les
        fichiers que vous avez choisis, ou seulement leurs titres en profil de compétences ; jamais les commentaires de
        l'équipe.
      </p>
      <form
        aria-label="Créer un lien de partage"
        className="flex flex-wrap items-end gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          share.mutate();
        }}
      >
        <label className="flex flex-col text-sm" htmlFor={`${id}-libelle`}>
          Pour qui (facultatif)
          <input id={`${id}-libelle`} className={INPUT} value={label} maxLength={100} onChange={(e) => setLabel(e.target.value)} />
        </label>
        <label className="flex flex-col text-sm" htmlFor={`${id}-duree`}>
          Valable
          <select id={`${id}-duree`} className={INPUT} value={days} onChange={(e) => setDays(e.target.value)}>
            <option value="7">7 jours</option>
            <option value="30">30 jours</option>
            <option value="90">90 jours</option>
          </select>
        </label>
        <label className="flex flex-col text-sm" htmlFor={`${id}-modele`}>
          Montre
          <select
            id={`${id}-modele`}
            className={INPUT}
            value={template}
            onChange={(e) => setTemplate(e.target.value as PresentationTemplateEnum)}
          >
            {TEMPLATES.map((t) => (
              <option key={t} value={t}>
                {TEMPLATE_LABELS[t]}
              </option>
            ))}
          </select>
        </label>
        <button type="submit" className={BUTTON_PRIMARY} disabled={share.isPending}>
          Créer le lien
        </button>
      </form>
      {created?.token && (
        <div role="status" className="space-y-1 rounded border border-vernis bg-vernis-soft p-3 text-sm">
          <p className="font-semibold">Copiez ce lien maintenant : il ne sera plus affiché.</p>
          <p className="break-all font-mono">{shareUrl(created.token)}</p>
          <button
            type="button"
            className={BUTTON_SECONDARY}
            onClick={() => {
              void navigator.clipboard?.writeText(shareUrl(created.token)).then(() => setCopied(true));
            }}
          >
            {copied ? "Copié" : "Copier le lien"}
          </button>
        </div>
      )}
      {error && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(error).join(" ")}
        </p>
      )}
      {links.length > 0 && (
        <table className="w-full text-sm">
          <caption className="sr-only">Liens de partage</caption>
          <thead>
            <tr className="text-left">
              <th scope="col">Pour</th>
              <th scope="col">Montre</th>
              <th scope="col">État</th>
              <th scope="col">Vues</th>
              <th scope="col">
                <span className="sr-only">Actions</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {links.map((link) => (
              <tr key={link.uuid}>
                <td>{link.label || "Sans libellé"}</td>
                <td>{TEMPLATE_LABELS[link.template ?? "document"]}</td>
                <td>
                  {link.revoked_at
                    ? `révoqué le ${formatDeadline(link.revoked_at)}`
                    : link.active
                      ? `valable jusqu'au ${formatDeadline(link.expires_at)}`
                      : `expiré le ${formatDeadline(link.expires_at)}`}
                </td>
                <td>{link.views}</td>
                <td>
                  {link.active && (
                    <button type="button" className={BUTTON_SECONDARY} onClick={() => revoke.mutate(link.uuid)}>
                      Révoquer
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
