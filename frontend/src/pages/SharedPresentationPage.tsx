import { useEffect } from "react";
import { useParams } from "react-router";

import { useV1SharedRetrieve } from "../lib/api/generated/endpoints/v1/v1";
import type { SharedFile, SharedPresentation } from "../lib/api/generated/model";
import { formatDeadline } from "../lib/finals";

/** Profil de compétences : par compétence puis par savoir-être, les titres seuls. */
function Profile({ data, pdf }: { data: SharedPresentation; pdf: string }) {
  const block = (name: string, titles: string[]) => (
    <div key={name} className="space-y-1">
      <h3 className="font-semibold">{name}</h3>
      <ul className="list-disc space-y-0.5 pl-5">
        {titles.map((title, i) => (
          <li key={i}>{title}</li>
        ))}
      </ul>
    </div>
  );
  return (
    <>
      <header className="space-y-2 border-b-4 border-vernis pb-3">
        <h1 className="font-display text-3xl font-bold">{data.student}</h1>
        <p className="text-lg font-semibold text-vernis">{data.title}</p>
        {data.intro && <p className="whitespace-pre-line">{data.intro}</p>}
        <p className="text-sm">
          <a href={pdf} className="text-vernis underline">
            Télécharger en PDF
          </a>
        </p>
      </header>
      {data.competences.length > 0 && (
        <section className="space-y-3">
          <h2 className="font-display text-sm font-semibold uppercase tracking-wider text-vernis">Compétences</h2>
          {data.competences.map((c) => block(c.name, c.items.map((item) => item.title)))}
        </section>
      )}
      {data.soft_skills.length > 0 && (
        <section className="space-y-3">
          <h2 className="font-display text-sm font-semibold uppercase tracking-wider text-vernis">Savoir-être</h2>
          {data.soft_skills.map((s) => block(s.name, s.items.map((item) => item.title)))}
        </section>
      )}
    </>
  );
}

/** Page lue par le destinataire d'un lien de partage : sans compte, hors de la coquille de l'application. */
export default function SharedPresentationPage() {
  const { token = "" } = useParams();
  const shared = useV1SharedRetrieve(token, { query: { retry: false } });
  const base = `/api/v1/shared/${token}`;

  useEffect(() => {
    const robots = document.createElement("meta");
    robots.name = "robots";
    robots.content = "noindex, nofollow";
    document.head.appendChild(robots);
    return () => robots.remove();
  }, []);
  useEffect(() => {
    document.title = shared.data ? `${shared.data.title} · ${shared.data.student}` : "Portfolio entreprise";
  }, [shared.data]);

  const file = (f: SharedFile) =>
    f.mime.startsWith("image/") ? (
      <figure key={f.sha256} className="space-y-1">
        <img src={`${base}/files/${f.sha256}/thumb/1024`} alt={f.caption || "Image"} className="max-h-96 rounded border border-trait" />
        {f.caption && <figcaption className="text-sm text-slate-600">{f.caption}</figcaption>}
      </figure>
    ) : (
      <a key={f.sha256} href={`${base}/files/${f.sha256}`} className="underline">
        {f.caption || "Fichier joint"}
      </a>
    );

  return (
    <main className="mx-auto max-w-3xl space-y-6 px-4 py-8">
      {shared.isError && (
        <p role="alert">Ce lien n'est pas valable : il a peut-être expiré ou été révoqué. Demandez-en un nouveau à l'étudiant.</p>
      )}
      {shared.isLoading && <p role="status">Chargement…</p>}
      {shared.data?.template === "profile" && <Profile data={shared.data} pdf={`${base}/export/?as=pdf`} />}
      {shared.data && shared.data.template !== "profile" && (
        <>
          <header className="space-y-2">
            <h1 className="font-display text-3xl font-bold">{shared.data.title}</h1>
            <p className="text-slate-600">{shared.data.student}</p>
            {shared.data.intro && <p className="whitespace-pre-line">{shared.data.intro}</p>}
            <p className="text-sm">
              <a href={`${base}/export/?as=pdf`} className="text-vernis underline">
                Télécharger en PDF
              </a>
            </p>
          </header>
          {shared.data.competences.map((c) => (
            <section key={c.name} className="space-y-4">
              <h2 className="border-b-2 border-vernis font-display text-xl font-semibold text-vernis">{c.name}</h2>
              {c.items.map((item, i) => (
                <article key={i} className="space-y-2">
                  <h3 className="font-semibold">{item.title}</h3>
                  {item.text && <p className="whitespace-pre-line">{item.text}</p>}
                  {item.files.length > 0 && <div className="flex flex-wrap gap-3">{item.files.map(file)}</div>}
                </article>
              ))}
            </section>
          ))}
          {shared.data.soft_skills.length > 0 && (
            <section className="space-y-4">
              <h2 className="border-b-2 border-vernis font-display text-xl font-semibold text-vernis">Savoir-être</h2>
              {shared.data.soft_skills.map((s) => (
                <div key={s.name} className="space-y-3">
                  <h3 className="font-semibold text-vernis">{s.name}</h3>
                  {s.description && <p className="text-sm italic text-slate-600">{s.description}</p>}
                  {s.items.map((item, i) => (
                    <article key={i} className="space-y-2">
                      <h4 className="font-semibold">{item.title}</h4>
                      {item.text && <p className="whitespace-pre-line">{item.text}</p>}
                      {item.files.length > 0 && <div className="flex flex-wrap gap-3">{item.files.map(file)}</div>}
                    </article>
                  ))}
                </div>
              ))}
            </section>
          )}
        </>
      )}
      {shared.data && (
        <footer className="text-sm text-slate-600">
          Portfolio partagé depuis Jalonia · lien valable jusqu'au {formatDeadline(shared.data.expires_at)}.
        </footer>
      )}
    </main>
  );
}
