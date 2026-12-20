import { useState } from "react";

import { errorPayload, http } from "../../lib/http";
import { attachmentName, saveBlob } from "../../lib/download";

/** Télécharge un export en PDF (PAÉ, PAÉ final) ; la conversion prend quelques secondes et peut échouer (service absent). */
export function PdfExport({
  url,
  params = {},
  fallback = "pae.pdf",
  label = "document PDF",
}: {
  url: string;
  params?: Record<string, string>;
  fallback?: string;
  label?: string;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function download() {
    setBusy(true);
    setError(null);
    try {
      const response = await http.request<Blob>({
        method: "GET",
        url,
        params: { ...params, as: "pdf" },
        responseType: "blob",
      });
      saveBlob(response.data, attachmentName(response.headers?.["content-disposition"], fallback));
    } catch (failure) {
      const payload = errorPayload<Blob>(failure);
      const detail = payload instanceof Blob ? await detailOf(payload) : undefined;
      setError(detail ?? "Impossible de produire le PDF.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button type="button" onClick={download} disabled={busy} className="text-jalonia-700 underline disabled:opacity-60">
        {busy ? "PDF en préparation…" : label}
      </button>
      {error && (
        <span role="alert" className="text-red-700">
          {error}
        </span>
      )}
    </>
  );
}

async function detailOf(blob: Blob): Promise<string | undefined> {
  try {
    const body: unknown = JSON.parse(await blob.text());
    return typeof body === "object" && body !== null && "detail" in body && typeof body.detail === "string" ? body.detail : undefined;
  } catch {
    return undefined;
  }
}
