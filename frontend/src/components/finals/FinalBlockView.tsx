import { useId, useState } from "react";

import { v1FinalsUpdateBlockCreate } from "../../lib/api/generated/endpoints/v1/v1";
import type { FinalBlock } from "../../lib/api/generated/model";
import { CRITERION_LABELS } from "../../lib/finals";
import { PROVE_QUESTIONS } from "../../lib/pae";
import { apiErrorMessages } from "../../lib/situations";
import { formatDate, thumbUrl } from "../../lib/traces";
import { BUTTON_PRIMARY, BUTTON_SECONDARY } from "../../lib/ui";
import { useFinalAction } from "./useFinalAction";

const EDITABLE_TEXT = new Set(["heading", "text", "quote", "criterion"]);

/** Contenu d'un bloc, tel que le lecteur le voit. */
export function BlockContent({ block }: { block: FinalBlock }) {
  switch (block.kind) {
    case "heading":
      return <h4 className="font-display text-lg font-semibold">{block.text}</h4>;
    case "quote":
      return <blockquote className="border-l-4 border-vernis pl-3 italic text-slate-700">{block.text}</blockquote>;
    case "criterion":
      return (
        <div>
          <h4 className="font-semibold">{CRITERION_LABELS[block.criterion as keyof typeof CRITERION_LABELS]}</h4>
          <p className="whitespace-pre-line">{block.text}</p>
        </div>
      );
    case "proof": {
      const proof = block.proof;
      if (!proof) return null;
      return (
        <div className="space-y-2 rounded-md border border-trait bg-papier p-3">
          <p>
            <span className="text-sm text-slate-600">Preuve validée</span>{" "}
            <strong>{proof.title}</strong>
            {proof.outcomes.length > 0 && <span className="text-sm text-slate-600"> ({proof.outcomes.join(", ")})</span>}
          </p>
          <dl className="space-y-1 text-sm">
            {PROVE_QUESTIONS.filter((q) => proof.analysis[q.key]).map((q) => (
              <div key={q.key}>
                <dt className="font-medium">{q.label}</dt>
                <dd className="whitespace-pre-line">{proof.analysis[q.key]}</dd>
              </div>
            ))}
          </dl>
          {proof.traces.length > 0 && (
            <p className="text-sm text-slate-700">Traces : {proof.traces.map((t) => `${t.title} (${t.situation})`).join(", ")}</p>
          )}
        </div>
      );
    }
    case "trace": {
      const trace = block.trace;
      if (!trace) return <p className="text-sm text-slate-500">Trace supprimée depuis.</p>;
      return (
        <div className="space-y-2 rounded-md border border-trait p-3">
          <p>
            <span className="text-sm text-slate-600">Trace</span> <strong>{trace.title}</strong>{" "}
            <span className="text-sm text-slate-600">
              ({trace.situation}, {formatDate(trace.captured_at)})
            </span>
          </p>
          {trace.body && <p className="whitespace-pre-line text-sm">{trace.body}</p>}
          {trace.url && (
            <p className="text-sm">
              <a href={trace.url} className="text-vernis underline" rel="noreferrer noopener" target="_blank">
                {trace.url}
              </a>
            </p>
          )}
          {trace.files.some((f) => f.mime.startsWith("image/")) && (
            <div className="flex flex-wrap gap-2">
              {trace.files
                .filter((f) => f.mime.startsWith("image/"))
                .map((f) => (
                  <img key={f.id} src={thumbUrl(f.sha256)} alt={f.caption || `Image de la trace ${trace.title}`} className="h-24 rounded border border-trait" />
                ))}
            </div>
          )}
          {block.caption && <p className="text-sm italic">{block.caption}</p>}
        </div>
      );
    }
    case "image":
      return block.image ? (
        <figure className="space-y-1">
          <img src={thumbUrl(block.image.sha256, 1024)} alt={block.caption || "Image du PAÉ final"} className="max-h-96 rounded border border-trait" />
          {block.caption && <figcaption className="text-sm text-slate-700">{block.caption}</figcaption>}
        </figure>
      ) : null;
    default:
      return <p className="whitespace-pre-line">{block.text}</p>;
  }
}

/** Modification du texte (ou de la légende) d'un bloc. */
function EditText({ final, block, onDone }: { final: string; block: FinalBlock; onDone: () => void }) {
  const id = useId();
  const textual = EDITABLE_TEXT.has(block.kind);
  const [value, setValue] = useState(textual ? block.text : block.caption);
  const save = useFinalAction(() => v1FinalsUpdateBlockCreate(final, textual ? { block: block.id, text: value } : { block: block.id, caption: value }), onDone);
  return (
    <form
      className="space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate(undefined);
      }}
    >
      <label htmlFor={`${id}-texte`} className="text-sm font-medium">
        {textual ? "Texte du bloc" : "Légende"}
      </label>
      {block.kind === "heading" || !textual ? (
        <input id={`${id}-texte`} className="w-full rounded-md border border-trait px-2.5 py-1.5" value={value} onChange={(e) => setValue(e.target.value)} />
      ) : (
        <textarea id={`${id}-texte`} rows={5} className="w-full rounded-md border border-trait px-2.5 py-1.5" value={value} onChange={(e) => setValue(e.target.value)} />
      )}
      {save.isError && (
        <p role="alert" className="text-red-800">
          {apiErrorMessages(save.error).join(" ")}
        </p>
      )}
      <div className="flex gap-2">
        <button type="submit" className={BUTTON_PRIMARY} disabled={save.isPending}>
          Enregistrer
        </button>
        <button type="button" className={BUTTON_SECONDARY} onClick={onDone}>
          Annuler
        </button>
      </div>
    </form>
  );
}

export type BlockControls = { onUp?: () => void; onDown?: () => void; onRemove: () => void };

const BLOCK_NAMES: Record<string, string> = {
  heading: "le titre",
  text: "le texte",
  quote: "la citation",
  criterion: "la réponse",
  proof: "la preuve",
  trace: "la trace",
  image: "l'image",
};

/** Un bloc, avec ses commandes quand l'étudiant compose son document. */
export function FinalBlockView({ final, block, controls }: { final: string; block: FinalBlock; controls?: BlockControls }) {
  const [editing, setEditing] = useState(false);
  const name = BLOCK_NAMES[block.kind] ?? "le bloc";
  const label = block.text || block.proof?.title || block.trace?.title || block.caption || "";
  const editable = controls && block.kind !== "proof";
  return (
    <li className="space-y-2">
      {editing ? <EditText final={final} block={block} onDone={() => setEditing(false)} /> : <BlockContent block={block} />}
      {controls && !editing && (
        <div className="flex flex-wrap gap-3 text-sm">
          {controls.onUp && (
            <button type="button" className="text-vernis underline" onClick={controls.onUp} aria-label={`Monter ${name} ${label}`.trim()}>
              Monter
            </button>
          )}
          {controls.onDown && (
            <button type="button" className="text-vernis underline" onClick={controls.onDown} aria-label={`Descendre ${name} ${label}`.trim()}>
              Descendre
            </button>
          )}
          {editable && (
            <button type="button" className="text-vernis underline" onClick={() => setEditing(true)} aria-label={`Modifier ${name} ${label}`.trim()}>
              {EDITABLE_TEXT.has(block.kind) ? "Modifier" : "Légende"}
            </button>
          )}
          <button type="button" className="text-red-800 underline" onClick={controls.onRemove} aria-label={`Retirer ${name} ${label}`.trim()}>
            Retirer
          </button>
        </div>
      )}
    </li>
  );
}
