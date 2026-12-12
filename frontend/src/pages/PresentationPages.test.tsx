import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Me, Presentation, PresentationItem, PresentationSoftSkillItem } from "../lib/api/generated/model";
import { http } from "../lib/http";
import type { RequestConfig } from "../test/http";
import { renderAt } from "../test/render";

const student: Me = {
  uuid: "s1",
  username: "p99000001",
  first_name: "Chloé",
  last_name: "Martin",
  email: "",
  is_student: true,
  dev_login: false,
  tracks: [],
  roles: [],
  departments: [],
};
const ppp: Me = { ...student, uuid: "t1", first_name: "Paul", last_name: "Durand", is_student: false, roles: [{ role: "ppp_teacher", department: "GEII", scope_type: "", scope_id: "" }] };

const competence = (n: number) => ({ uuid: `c${n}`, number: n, short_name: `C${n}`, name: `Compétence ${n}`, track: null });
const file = (id: number, caption: string) => ({ id, sha256: `sha${id}`, mime: "image/png", size: 10, width: 20, height: 20, caption });

const item = (over: Partial<PresentationItem> = {}): PresentationItem => ({
  id: 1,
  proof: "p1",
  validated: true,
  title: "Alimentation 5 V",
  text: "",
  files: [],
  comments: [],
  available_files: [file(11, "Banc de test"), file(12, "Schéma")],
  ...over,
});

const softItem = (over: Partial<PresentationSoftSkillItem> = {}): PresentationSoftSkillItem => ({
  id: 7,
  trace: "t1",
  shown: true,
  title: "Réunion du projet",
  text: "",
  files: [],
  comments: [],
  available_files: [file(21, "Tableau de l'équipe")],
  ...over,
});
const teamwork = { uuid: "k1", name: "Travail en équipe", description: "Coopérer." };

const presentation = (over: Partial<Presentation> = {}): Presentation => ({
  uuid: "e1",
  student: { uuid: "s1", first_name: "Chloé", last_name: "Martin" },
  title: "Candidature alternance",
  intro: "",
  template: "document",
  competences: [{ competence: competence(1), items: [item(), item({ id: 2, proof: "p2", title: "Filtre", available_files: [] })] }],
  available_proofs: [{ uuid: "p3", title: "Mesures", competence: "C2" }],
  soft_skills: [],
  available_soft_skill_traces: [],
  can_edit: true,
  can_comment: false,
  links: [],
  created_at: "2026-12-12T10:00:00Z",
  updated_at: "2026-12-12T10:00:00Z",
  ...over,
});

const TOKEN = "a".repeat(43);
const sharedDocument = {
  template: "document",
  title: "Candidature alternance",
  student: "Chloé Martin",
  intro: "Alternante en GEII.",
  expires_at: "2027-01-11T10:00:00Z",
  competences: [{ name: "Compétence 1", items: [{ title: "Concevoir une alimentation", text: "Du besoin au prototype.", files: [{ sha256: "sha11", mime: "image/png", caption: "Banc de test" }] }] }],
  soft_skills: [{ name: "Travail en équipe", description: "Coopérer.", items: [{ title: "Animer une équipe", text: "Réunions hebdomadaires.", files: [] }] }],
};

function mockApi(me: Me, document: Presentation) {
  const calls: RequestConfig[] = [];
  vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) => {
    calls.push(config);
    if (config.url === `/api/v1/shared/${TOKEN}/`) return { data: sharedDocument };
    if (config.url === "/api/v1/presentations/e1/share/")
      return { data: { uuid: "l1", label: "Dupont", created_at: "", expires_at: "2027-01-11T10:00:00Z", revoked_at: null, views: 0, last_viewed_at: null, active: true, token: TOKEN } };
    if (config.url === "/api/v1/me") return { data: me };
    if (config.url === "/api/v1/presentations/" && config.method?.toUpperCase() === "POST") return { data: { ...document, uuid: "e2" } };
    if (config.url === "/api/v1/presentations/") return { data: [document] };
    return { data: document };
  });
  return calls;
}

const posted = (calls: RequestConfig[], url: string) => calls.find((c) => c.url === url && c.method?.toUpperCase() === "POST")?.data;

beforeEach(() => vi.restoreAllMocks());

describe("Portfolio entreprise", () => {
  it("test_l_etudiant_cree_et_compose", async () => {
    const user = userEvent.setup();
    const calls = mockApi(student, presentation());
    renderAt("/portfolio-entreprise");
    expect(await screen.findByRole("link", { name: "Candidature alternance" })).toBeInTheDocument();
    await user.type(screen.getByLabelText("Titre (ex. Candidature alternance)"), "Poursuite d'études");
    await user.click(screen.getByRole("button", { name: "Créer" }));
    expect(posted(calls, "/api/v1/presentations/")).toEqual({ title: "Poursuite d'études" });

    // Ajout d'une preuve validée, reformulation, fichiers montrés, ordre.
    expect(await screen.findByRole("heading", { name: "Compétence 1" })).toBeInTheDocument();
    const add = screen.getByRole("form", { name: "Ajouter une preuve validée" });
    await user.selectOptions(within(add).getByLabelText("Preuve validée"), "p3");
    await user.click(within(add).getByRole("button", { name: "Ajouter" }));
    expect(posted(calls, "/api/v1/presentations/e1/add-item/")).toEqual({ proof: "p3" });

    const form = screen.getByRole("form", { name: "Élément : Alimentation 5 V" });
    const title = within(form).getByLabelText("Titre, pour un recruteur");
    await user.clear(title);
    await user.type(title, "Concevoir une alimentation");
    await user.type(within(form).getByLabelText(/Ce que vous savez faire/), "Du cahier des charges au prototype.");
    await user.click(within(form).getByRole("checkbox", { name: "Banc de test" }));
    await user.click(within(form).getByRole("button", { name: "Enregistrer" }));
    expect(posted(calls, "/api/v1/presentations/e1/update-item/")).toEqual({
      item: 1,
      title: "Concevoir une alimentation",
      text: "Du cahier des charges au prototype.",
      files: [11],
    });
    expect(within(form).getByRole("button", { name: "Monter" })).toBeDisabled();
    await user.click(within(form).getByRole("button", { name: "Descendre" }));
    expect(posted(calls, "/api/v1/presentations/e1/move-item/")).toEqual({ item: 1, position: 1 });
  });

  it("test_savoir_etre_ajoute_et_reformule", async () => {
    const user = userEvent.setup();
    const calls = mockApi(
      student,
      presentation({
        soft_skills: [{ soft_skill: teamwork, items: [softItem()] }],
        available_soft_skill_traces: [{ soft_skill: "k2", soft_skill_name: "Rigueur", trace: "t2", title: "Mesures au banc" }],
      }),
    );
    renderAt("/portfolio-entreprise/e1");
    const section = await screen.findByRole("region", { name: "Savoir-être" });
    expect(within(section).getByRole("heading", { name: "Travail en équipe" })).toBeInTheDocument();
    const add = within(section).getByRole("form", { name: "Ajouter une trace de savoir-être" });
    await user.selectOptions(within(add).getByLabelText("Trace étiquetée"), "k2|t2");
    await user.click(within(add).getByRole("button", { name: "Ajouter" }));
    expect(posted(calls, "/api/v1/presentations/e1/add-soft-skill-item/")).toEqual({ soft_skill: "k2", trace: "t2" });

    const form = within(section).getByRole("form", { name: "Élément : Réunion du projet" });
    const title = within(form).getByLabelText("Titre, pour un recruteur");
    await user.clear(title);
    await user.type(title, "Animer une équipe");
    await user.type(within(form).getByLabelText(/Comment vous l'avez montré/), "Réunions hebdomadaires.");
    await user.click(within(form).getByRole("checkbox", { name: "Tableau de l'équipe" }));
    await user.click(within(form).getByRole("button", { name: "Enregistrer" }));
    expect(posted(calls, "/api/v1/presentations/e1/update-soft-skill-item/")).toEqual({
      item: 7,
      title: "Animer une équipe",
      text: "Réunions hebdomadaires.",
      files: [21],
    });
    await user.click(within(form).getByRole("button", { name: "Retirer" }));
    expect(posted(calls, "/api/v1/presentations/e1/remove-soft-skill-item/")).toEqual({ item: 7 });
  });

  it("test_savoir_etre_plus_porte_signale", async () => {
    mockApi(student, presentation({ competences: [], soft_skills: [{ soft_skill: teamwork, items: [softItem({ shown: false })] }] }));
    renderAt("/portfolio-entreprise/e1");
    expect(await screen.findByRole("note")).toHaveTextContent("ne porte plus ce savoir-être");
  });

  it("test_savoir_etre_lu_par_l_equipe", async () => {
    const shownItem = softItem({ title: "Animer une équipe", files: [file(21, "Tableau de l'équipe")] });
    const user = userEvent.setup();
    const calls = mockApi(
      ppp,
      presentation({ can_edit: false, can_comment: true, soft_skills: [{ soft_skill: teamwork, items: [shownItem] }] }),
    );
    renderAt("/portfolio-entreprise/e1");
    const section = await screen.findByRole("region", { name: "Savoir-être" });
    expect(within(section).getByRole("heading", { name: "Animer une équipe" })).toBeInTheDocument();
    expect(within(section).getByRole("img", { name: "Tableau de l'équipe" })).toBeInTheDocument();
    expect(within(section).queryByRole("form", { name: /Élément/ })).not.toBeInTheDocument();
    const form = within(section).getByRole("form", { name: "Commenter : Animer une équipe" });
    await user.type(within(form).getByLabelText("Commentaire pour aider à reformuler"), "Donnez un exemple.");
    await user.click(within(form).getByRole("button", { name: "Commenter" }));
    expect(posted(calls, "/api/v1/presentations/e1/comment/")).toEqual({ soft_skill_item: 7, text: "Donnez un exemple." });
  });

  it("test_preuve_plus_validee_signalee", async () => {
    mockApi(student, presentation({ competences: [{ competence: competence(1), items: [item({ validated: false })] }] }));
    renderAt("/portfolio-entreprise/e1");
    expect(await screen.findByRole("note")).toHaveTextContent("n'est plus validée");
  });

  it("test_l_enseignant_de_ppp_lit", async () => {
    const shown = item({ title: "Concevoir une alimentation", text: "Du prototype au client.", files: [file(11, "Banc de test")] });
    // Pour un lecteur, le serveur n'envoie ni les fichiers disponibles ni les preuves à ajouter.
    const readable = Object.fromEntries(Object.entries(shown).filter(([k]) => k !== "available_files")) as PresentationItem;
    const full = presentation({ can_edit: false, competences: [{ competence: competence(1), items: [readable] }] });
    const document = Object.fromEntries(Object.entries(full).filter(([k]) => k !== "available_proofs")) as Presentation;
    mockApi(ppp, document);
    renderAt("/portfolio-entreprise/e1");
    expect(await screen.findByRole("heading", { name: "Candidature alternance" })).toBeInTheDocument();
    expect(screen.getByText("Chloé Martin")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Concevoir une alimentation" })).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Banc de test" })).toBeInTheDocument();
    expect(screen.queryByRole("form", { name: /Élément/ })).not.toBeInTheDocument();
  });

  it("test_l_equipe_commente", async () => {
    const user = userEvent.setup();
    const calls = mockApi(ppp, presentation({ can_edit: false, can_comment: true }));
    renderAt("/portfolio-entreprise");
    expect(await screen.findByRole("link", { name: "Portfolios entreprise" })).toBeInTheDocument(); // menu de l'équipe
    await user.click(screen.getByRole("link", { name: "Candidature alternance" }));
    const form = await screen.findByRole("form", { name: "Commenter : Alimentation 5 V" });
    await user.type(within(form).getByLabelText("Commentaire pour aider à reformuler"), "Chiffrez le résultat.");
    await user.click(within(form).getByRole("button", { name: "Commenter" }));
    expect(posted(calls, "/api/v1/presentations/e1/comment/")).toEqual({ item: 1, text: "Chiffrez le résultat." });
    const full = screen.getByRole("group", { name: "Exporter : Portfolio complet" });
    expect(within(full).getByRole("link", { name: "page web (HTML)" })).toHaveAttribute("href", "/api/v1/presentations/e1/export/?as=html&template=document");
  });

  it("test_l_etudiant_marque_un_commentaire_traite", async () => {
    const user = userEvent.setup();
    const comment = { id: 7, author: { uuid: "t1", first_name: "Paul", last_name: "Durand" }, text: "Chiffrez le résultat.", created_at: "2026-12-12T10:00:00Z", resolved_at: null };
    const own = mockApi(student, presentation({ competences: [{ competence: competence(1), items: [item({ comments: [comment] })] }] }));
    renderAt("/portfolio-entreprise/e1");
    const comments = await screen.findByRole("group", { name: "Commentaires : Alimentation 5 V" });
    expect(within(comments).getByText("Chiffrez le résultat.")).toBeInTheDocument();
    expect(within(comments).queryByRole("form")).not.toBeInTheDocument();
    await user.click(within(comments).getByRole("button", { name: "Marquer comme traité" }));
    expect(posted(own, "/api/v1/presentations/e1/resolve-comment/")).toEqual({ comment: 7 });
  });

  it("test_l_etudiant_partage_et_revoque", async () => {
    const user = userEvent.setup();
    const link = { uuid: "l0", label: "Ancien", template: "profile" as const, created_at: "", expires_at: "2027-01-11T10:00:00Z", revoked_at: null, views: 3, last_viewed_at: null, active: true };
    const calls = mockApi(student, presentation({ links: [link] }));
    renderAt("/portfolio-entreprise/e1");
    const form = await screen.findByRole("form", { name: "Créer un lien de partage" });
    await user.type(within(form).getByLabelText("Pour qui (facultatif)"), "Dupont");
    await user.selectOptions(within(form).getByLabelText("Valable"), "7");
    await user.selectOptions(within(form).getByLabelText("Montre"), "profile");
    await user.click(within(form).getByRole("button", { name: "Créer le lien" }));
    expect(posted(calls, "/api/v1/presentations/e1/share/")).toEqual({ label: "Dupont", days: 7, template: "profile" });
    expect(await screen.findByText(`${window.location.origin}/partage/${TOKEN}`)).toBeInTheDocument();
    expect(screen.getByText("Copiez ce lien maintenant : il ne sera plus affiché.")).toBeInTheDocument();
    const row = screen.getByRole("row", { name: /Ancien/ });
    expect(within(row).getByRole("cell", { name: "3" })).toBeInTheDocument();
    expect(within(row).getByRole("cell", { name: "Profil de compétences" })).toBeInTheDocument();
    await user.click(within(row).getByRole("button", { name: "Révoquer" }));
    expect(posted(calls, "/api/v1/presentations/e1/revoke-link/")).toEqual({ link: "l0" });
  });

  it("test_choisir_le_modele_et_exporter", async () => {
    const user = userEvent.setup();
    const calls = mockApi(student, presentation());
    renderAt("/portfolio-entreprise/e1");
    const header = await screen.findByRole("form", { name: "Titre et présentation" });
    await user.selectOptions(within(header).getByLabelText(/Modèle/), "profile");
    expect(within(header).getByText(/tient sur une page/)).toBeInTheDocument();
    await user.click(within(header).getByRole("button", { name: "Enregistrer" }));
    const patched = calls.find((c) => c.url === "/api/v1/presentations/e1/" && c.method?.toUpperCase() === "PATCH");
    expect(patched?.data).toEqual({ title: "Candidature alternance", intro: "", template: "profile" });
    const profile = screen.getByRole("group", { name: "Exporter : Profil de compétences" });
    expect(within(profile).getByRole("link", { name: "page web (HTML)" })).toHaveAttribute(
      "href",
      "/api/v1/presentations/e1/export/?as=html&template=profile",
    );
  });

  it("test_page_publique_en_profil", async () => {
    vi.spyOn(http, "request").mockImplementation(async () => ({
      data: {
        ...sharedDocument,
        template: "profile",
        competences: [{ name: "Compétence 1", items: [{ title: "Concevoir une alimentation", text: "", files: [] }] }],
        soft_skills: [{ name: "Rigueur", description: "", items: [{ title: "Tracer ses mesures", text: "", files: [] }] }],
      },
    }));
    renderAt(`/partage/${TOKEN}`);
    expect(await screen.findByRole("heading", { level: 1, name: "Chloé Martin" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Compétences" })).toBeInTheDocument();
    expect(screen.getAllByRole("listitem")).toHaveLength(2);
    expect(screen.getByText("Concevoir une alimentation")).toBeInTheDocument();
    expect(screen.getByText("Tracer ses mesures")).toBeInTheDocument();
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });

  it("test_page_publique_sans_compte", async () => {
    const calls = mockApi(student, presentation());
    renderAt(`/partage/${TOKEN}`);
    expect(await screen.findByRole("heading", { name: "Candidature alternance" })).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Banc de test" })).toHaveAttribute("src", `/api/v1/shared/${TOKEN}/files/sha11/thumb/1024`);
    expect(screen.getByRole("link", { name: "Télécharger en PDF" })).toHaveAttribute("href", `/api/v1/shared/${TOKEN}/export/?as=pdf`);
    expect(screen.getByRole("heading", { name: "Savoir-être" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Animer une équipe" })).toBeInTheDocument();
    expect(screen.getByText("Coopérer.")).toBeInTheDocument();
    expect(calls.some((c) => c.url === "/api/v1/me")).toBe(false); // hors de la coquille : pas de connexion demandée
    expect(screen.queryByRole("navigation", { name: "Navigation principale" })).not.toBeInTheDocument();
  });
});
