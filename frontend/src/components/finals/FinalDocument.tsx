import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Fragment, useId, useState } from "react";

import { v1FinalsSetTemplateCreate, v1FinalsSubmitCreate, v1FinalsUnlockCreate } from "../../lib/api/generated/endpoints/v1/v1";
import type { FinalPortfolio, TemplateEnum } from "../../lib/api/generated/model";
import { PdfExport } from "../pae/PdfExport";
import { STATE_LABELS, TEMPLATE_LABELS, formatDeadline } from "../../lib/finals";
import { apiErrorMessages } from "../../lib/situations";
import { BUTTON_PRIMARY, BUTTON_SECONDARY } from "../../lib/ui";
import { FinalPartView } from "./FinalPartView";
import { JuryPartView } from "./JuryPartView";
import { PartAssessment } from "./PartAssessment";
import { UnlockForm } from "./UnlockForm";
import { useFinalAction } from "./useFinalAction";

const fullName = (u: { first_name: string; last_name: string }) => `${u.first_name} ${u.last_name}`;

/** Choix de la trame, quand la demande le laisse à l'étudiant : rien n'est perdu en changeant. */
function TemplateSwitch({ final }: { final: FinalPortfolio }) {
  const id = useId();
  const change = useFinalAction((template: TemplateEnum) => v1FinalsSetTemplateCreate(final.uuid, { template }));
  return (
    <fieldset className="space-y-1">
      <legend className="text-sm font-semibold">Trame du document</legend>
      <div className="flex flex-wrap gap-4">
        {(["guided", "free"] as const).map((t) => (
          <label key={t} className="flex items-center gap-1.5">
            <input type="radio" name={`${id}-trame`} checked={final.template === t} disabled={change.isPending} onChange={() => change.mutate(t)} />
            {TEMPLATE_LABELS[t]}
          </label>
        ))}
      </div>
      <p className="text-sm text-slate-600">Changer de trame ne perd rien : le contenu est le même, seule la mise en forme change.</p>
    </fieldset>
  );
}

type Presentation = "template" | "jury";

/** La même matière, dans la trame de l'étudiant ou présentée AC par AC pour le jury. */
function PresentationSwitch({ value, onChange }: { value: Presentation; onChange: (p: Presentation) => void }) {
  const id = useId();
  const choices: readonly [Presentation, string][] = [
    ["template", "Trame de l'étudiant"],
    ["jury", "Vue jury"],
  ];
  return (
    <fieldset className="space-y-1">
      <legend className="text-sm font-semibold">Présentation</legend>
      <div className="flex flex-wrap gap-4">
        {choices.map(([key, label]) => (
          <label key={key} className="flex items-center gap-1.5">
            <input type="radio" name={`${id}-presentation`} checked={value === key} onChange={() => onChange(key)} />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/** Téléchargement du document, dans la présentation affichée (instantané s'il est remis). */
function Exports({ final, presentation }: { final: FinalPortfolio; presentation: Presentation }) {
  const base = `/api/v1/finals/${final.uuid}/export/`;
  const label = presentation === "jury" ? "en vue jury" : "dans sa trame";
  return (
    <p className="flex flex-wrap items-center gap-3 text-sm">
      <span className="font-semibold">Exporter {label} :</span>
      <a href={`${base}?as=html&view=${presentation}`} download className="text-vernis underline">
        page web (HTML)
      </a>
      <a href={`${base}?as=markdown&view=${presentation}`} download className="text-vernis underline">
        texte (Markdown)
      </a>
      <PdfExport url={base} params={{ view: presentation }} fallback="pae-final.pdf" />
    </p>
  );
}

/** Remise en deux temps : l'étudiant confirme, puis le document est figé. */
function Submit({ final }: { final: FinalPortfolio }) {
  const queryClient = useQueryClient();
  const [confirming, setConfirming] = useState(false);
  const submit = useMutation({
    mutationFn: () => v1FinalsSubmitCreate(final.uuid),
    onSuccess: () => queryClient.invalidateQueries(),
  });
  return (
    <div className="space-y-2 border-t border-trait pt-4">
      {submit.isError && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(submit.error).join(" ")}
        </p>
      )}
      {confirming ? (
        <div className="space-y-2 rounded-md border border-vernis bg-vernis-soft p-3">
          <p>Une fois remis, votre PAÉ final ne se modifie plus. Enregistrez d'abord vos réponses en cours.</p>
          <div className="flex gap-2">
            <button type="button" className={BUTTON_PRIMARY} disabled={submit.isPending} onClick={() => submit.mutate()}>
              Confirmer la remise
            </button>
            <button type="button" className={BUTTON_SECONDARY} onClick={() => setConfirming(false)}>
              Annuler
            </button>
          </div>
        </div>
      ) : (
        <button type="button" className={BUTTON_PRIMARY} onClick={() => setConfirming(true)}>
          Remettre mon PAÉ final
        </button>
      )}
    </div>
  );
}

/** Situation du document : échéance, remise, ou échéance passée (seul un déblocage le rouvre). */
function Status({ final }: { final: FinalPortfolio }) {
  if (final.state === "submitted")
    return (
      <>
        <p className="font-semibold text-vernis">Remis le {formatDeadline(final.submitted_at as string)}.</p>
        {final.read_from === "snapshot" && final.snapshot_at && (
          <p className="text-sm text-slate-600">
            Document tel que remis le {formatDeadline(final.snapshot_at)} : les preuves et les traces modifiées depuis n'y changent rien.
          </p>
        )}
      </>
    );
  if (!final.is_open)
    return (
      <p role="note" className="rounded-md border border-amber-500 bg-amber-50 px-3 py-2 text-amber-900">
        L'échéance du {formatDeadline(final.deadline)} est passée. {final.can_unlock
          ? "Vous pouvez débloquer ce PAÉ final ci-dessous."
          : "Demandez à votre référent PAÉ de débloquer votre PAÉ final pour le terminer."}
      </p>
    );
  return (
    <p>
      À remettre avant le <strong>{formatDeadline(final.deadline)}</strong>
      {final.extended_until && " (échéance repoussée après un déblocage)"}.
    </p>
  );
}

/** PAÉ final : un document global, une partie par compétence demandée. */
export function FinalDocument({ final, showStudent = false }: { final: FinalPortfolio; showStudent?: boolean }) {
  const [unlocking, setUnlocking] = useState(false);
  const [presentation, setPresentation] = useState<Presentation>("template");
  const name = fullName(final.student);
  return (
    <article aria-labelledby={`final-${final.uuid}`} className="space-y-4 rounded-lg border border-trait bg-white p-5">
      <header className="space-y-1">
        <h2 id={`final-${final.uuid}`} className="font-display text-xl font-bold">
          {final.request.title}
          {showStudent && ` de ${name}`}
        </h2>
        <p className="text-sm text-slate-600">
          {STATE_LABELS[final.state]}, {final.parts.length} {final.parts.length > 1 ? "parties" : "partie"}
        </p>
        <Status final={final} />
      </header>
      {final.request.instructions && (
        <div className="rounded-md bg-papier px-3 py-2">
          <h3 className="text-sm font-semibold">Consignes</h3>
          <p className="whitespace-pre-line text-sm">{final.request.instructions}</p>
        </div>
      )}
      {final.can_edit && final.templates === "choice" ? (
        <TemplateSwitch final={final} />
      ) : (
        <p className="text-sm text-slate-600">{TEMPLATE_LABELS[final.template]}</p>
      )}
      <PresentationSwitch value={presentation} onChange={setPresentation} />
      <Exports final={final} presentation={presentation} />
      {final.parts.map((part) => (
        <Fragment key={part.id}>
          {presentation === "jury" ? (
            <JuryPartView part={part} atSubmission={final.read_from === "snapshot"} />
          ) : (
            <FinalPartView final={final.uuid} part={part} template={final.template} editable={final.can_edit} />
          )}
          <PartAssessment final={final} part={part} />
        </Fragment>
      ))}
      {final.can_edit && <Submit final={final} />}
      {final.can_unlock &&
        (unlocking ? (
          <UnlockForm
            name={name}
            unlock={(until, comment) => v1FinalsUnlockCreate(final.uuid, { until, comment })}
            onDone={() => setUnlocking(false)}
          />
        ) : (
          <button type="button" className={BUTTON_SECONDARY} onClick={() => setUnlocking(true)}>
            Débloquer ce PAÉ final
          </button>
        ))}
      {final.events.length > 0 && (
        <section aria-label="Historique" className="border-t border-trait pt-3 text-sm text-slate-700">
          <h3 className="font-semibold">Historique</h3>
          <ul className="list-disc pl-5">
            {final.events.map((e, i) => (
              <li key={i}>
                {e.kind === "submitted" ? "Remis" : `Débloqué jusqu'au ${formatDeadline(e.until as string)}`} le {formatDeadline(e.at)}
                {e.author && `, par ${fullName(e.author)}`}
                {e.comment && ` : ${e.comment}`}
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
