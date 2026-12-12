import { Link, useParams } from "react-router";

import { PresentationDocument } from "../components/presentation/PresentationDocument";
import { usePageTitle } from "../hooks/usePageTitle";
import { useV1PresentationsRetrieve } from "../lib/api/generated/endpoints/v1/v1";

export default function PresentationPage() {
  const { uuid = "" } = useParams();
  const presentation = useV1PresentationsRetrieve(uuid);
  usePageTitle(presentation.data?.title ?? "Portfolio entreprise");
  return (
    <section className="space-y-4">
      <p>
        <Link to="/portfolio-entreprise" className="text-sm underline">
          ← Portfolios entreprise
        </Link>
      </p>
      {presentation.isError && <p role="alert">Ce portfolio entreprise est introuvable.</p>}
      {!presentation.data && !presentation.isError && <p role="status">Chargement…</p>}
      {presentation.data && <PresentationDocument presentation={presentation.data} />}
    </section>
  );
}
