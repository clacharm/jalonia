import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Me, Portfolio, Programme, Semester, Situation, Trace } from "../lib/api/generated/model";
import { http } from "../lib/http";
import { formatSize } from "../lib/traces";
import { httpError, type RequestConfig } from "../test/http";
import { renderAt } from "../test/render";

const student: Me = {
  uuid: "me",
  username: "p99000001",
  first_name: "Alice",
  last_name: "Martin",
  email: "alice@example.org",
  is_student: true,
  dev_login: false,
  tracks: [],
  roles: [],
  departments: [],
};
const lead: Me = { ...student, uuid: "lead", is_student: false, roles: [{ role: "situation_lead", department: "GEII", scope_type: "situation", scope_id: "x1" }] };

const sae: Situation = {
  uuid: "x1",
  kind: "sae",
  origin: "institutional",
  department: "GEII",
  semester: "s1",
  semester_label: "S1 · 2026-2027",
  owner: null,
  title: "SAÉ 1.01",
  description: "",
  starts_on: null,
  ends_on: null,
  targeted_outcomes: [],
  outcomes: [],
  audience: null,
  can_edit: false,
};

function trace(overrides: Partial<Trace> = {}): Trace {
  return {
    uuid: "t1",
    kind: "photo",
    title: "Montage du hacheur",
    body: "J'ai câblé la carte.",
    url: "",
    captured_at: "2026-12-10T09:00:00Z",
    situation: { uuid: "x1", title: "SAÉ 1.01", kind: "sae" },
    owner: { uuid: "me", first_name: "Alice", last_name: "Martin" },
    files: [
      { id: 1, sha256: "a".repeat(64), mime: "image/jpeg", size: 2048, width: 64, height: 32, caption: "IMG_0042.jpg" },
      { id: 2, sha256: "b".repeat(64), mime: "application/pdf", size: 3 * 1024 * 1024, width: null, height: null, caption: "" },
    ],
    contextualization: { who: "", when: "", what: "", where: "" },
    context_status: "to_contextualize",
    created_at: "2026-12-10T09:00:00Z",
    updated_at: "2026-12-10T09:00:00Z",
    can_edit: true,
    outcomes: [],
    components: [],
    professional_situations: [],
    uses: [],
    ...overrides,
  };
}

const page = (results: unknown[]) => ({ data: { count: results.length, next: null, previous: null, results } });

function mockApi(me: Me, traces: Trace[], extra: Record<string, (config: RequestConfig) => unknown> = {}) {
  const calls: RequestConfig[] = [];
  vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) => {
    calls.push(config);
    const key = `${config.method?.toUpperCase() ?? "GET"} ${config.url}`;
    if (extra[key]) return { data: await extra[key](config) };
    switch (config.url) {
      case "/api/v1/me":
        return { data: me };
      case "/api/v1/semesters/":
        return page([]);
      case "/api/v1/situations/":
        return page([sae]);
      case "/api/v1/situations/x1/":
        return { data: sae };
      case "/api/v1/traces/":
        return page(traces);
    }
    const found = traces.find((t) => config.url === `/api/v1/traces/${t.uuid}/`);
    if (found) return { data: found };
    throw httpError(404, { detail: "Introuvable." });
  });
  return calls;
}


/** Ouvre la fenêtre de dépôt depuis la page et renvoie son formulaire. */
async function openDeposit(user: ReturnType<typeof userEvent.setup>): Promise<HTMLElement> {
  await user.click(await screen.findByRole("button", { name: "Déposer une trace" }));
  return screen.getByRole("form", { name: "Déposer une trace" });
}

describe("dépôt depuis une situation", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("test_depot_avec_fichiers", async () => {
    const user = userEvent.setup();
    let form: FormData | undefined;
    mockApi(student, [trace()], {
      "POST /api/v1/traces/": (config) => {
        form = config.data as FormData;
        return trace();
      },
    });
    renderAt("/situations/x1");
    const deposit = await openDeposit(user);
    await user.type(within(deposit).getByLabelText("Titre"), "Montage du hacheur");
    const photo = new File(["photo"], "IMG_0042.jpg", { type: "image/jpeg" });
    await user.upload(within(deposit).getByLabelText(/Fichiers/), photo);
    await user.click(within(deposit).getByRole("button", { name: "Déposer la trace" }));

    expect(await screen.findByRole("heading", { level: 1, name: "Montage du hacheur" })).toBeInTheDocument();
    expect(form?.get("situation")).toBe("x1");
    expect(form?.get("title")).toBe("Montage du hacheur");
    expect((form?.get("files") as File).name).toBe("IMG_0042.jpg");
    expect(form?.get("client_uuid")).toMatch(/^[0-9a-f-]{36}$/);
  });

  it("test_depot_vide_refuse_sans_envoi", async () => {
    const user = userEvent.setup();
    const calls = mockApi(student, []);
    renderAt("/situations/x1");
    const deposit = await openDeposit(user);
    await user.click(within(deposit).getByRole("button", { name: "Déposer la trace" }));
    expect(within(deposit).getByRole("alert")).toHaveTextContent("Le titre est obligatoire.");
    await user.type(within(deposit).getByLabelText("Titre"), "x");
    await user.click(within(deposit).getByRole("button", { name: "Déposer la trace" }));
    expect(within(deposit).getByRole("alert")).toHaveTextContent("Ajoutez un texte, un lien ou au moins un fichier.");
    expect(calls.some((c) => c.method === "POST")).toBe(false);
  });

  it("test_fichier_refuse_par_le_serveur", async () => {
    const user = userEvent.setup();
    mockApi(student, [], {
      "POST /api/v1/traces/": () => {
        throw httpError(400, { files: ["virus.exe : Type de fichier non accepté (images, PDF ou texte seulement)."] });
      },
    });
    renderAt("/situations/x1");
    const deposit = await openDeposit(user);
    await user.type(within(deposit).getByLabelText("Titre"), "x");
    await user.type(within(deposit).getByLabelText("Lien"), "https://example.org");
    await user.click(within(deposit).getByRole("button", { name: "Déposer la trace" }));
    expect(await within(deposit).findByRole("alert")).toHaveTextContent("virus.exe : Type de fichier non accepté");
  });

  it("test_equipe_voit_les_traces_sans_formulaire", async () => {
    mockApi(lead, [trace()]);
    renderAt("/situations/x1?onglet=traces");
    expect(await screen.findByRole("tab", { name: "Traces déposées", selected: true })).toBeInTheDocument();
    expect(await screen.findByText(/Photo · Alice Martin/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Déposer une trace" })).not.toBeInTheDocument();
  });
});

describe("bibliothèque", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("test_filtres", async () => {
    const user = userEvent.setup();
    const calls = mockApi(student, [trace(), trace({ uuid: "t2", title: "Robot", kind: "link", files: [], context_status: "done" })]);
    renderAt("/bibliotheque");
    expect(await screen.findByRole("link", { name: "Montage du hacheur" })).toHaveAttribute("href", "/traces/t1");
    expect(screen.getAllByText("à contextualiser")).toHaveLength(1);
    expect(screen.getByText(/Lien · SAÉ 1.01/)).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Situation"), "x1");
    await user.click(screen.getByLabelText("À contextualiser seulement"));
    await user.type(screen.getByLabelText("Rechercher"), "hacheur");
    const last = calls.filter((c) => c.url === "/api/v1/traces/").at(-1);
    expect(last?.params).toEqual({ student: "me", situation: "x1", context_status: "to_contextualize", q: "hacheur" });
    expect(document.title).toBe("Bibliothèque · Jalonia");
  });

  it("test_vide_et_erreur", async () => {
    mockApi(student, []);
    const { unmount } = renderAt("/bibliotheque");
    expect(await screen.findByText("Aucune trace pour ces critères.")).toBeInTheDocument();
    unmount();
    vi.restoreAllMocks();
    mockApi(student, [], {
      "GET /api/v1/traces/": () => {
        throw httpError(500);
      },
    });
    renderAt("/bibliotheque");
    expect(await screen.findByRole("alert", {}, { timeout: 4000 })).toHaveTextContent("Impossible de charger vos traces.");
  });

  it("test_lien_d_en_tete_pour_l_etudiant", async () => {
    mockApi(student, []);
    renderAt("/");
    expect(await screen.findByRole("link", { name: "Bibliothèque" })).toHaveAttribute("href", "/bibliotheque");
  });
});

describe("page d'une trace", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("test_contenu_et_fichiers", async () => {
    mockApi(student, [trace({ url: "https://example.org/doc" })]);
    renderAt("/traces/t1");
    expect(await screen.findByRole("heading", { level: 1, name: "Montage du hacheur" })).toBeInTheDocument();
    expect(screen.getByText("J'ai câblé la carte.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "https://example.org/doc" })).toHaveAttribute("rel", "noopener noreferrer");
    expect(screen.getByRole("img", { name: "IMG_0042.jpg" })).toHaveAttribute("src", `/api/v1/files/${"a".repeat(64)}/thumb/1024`);
    expect(screen.getByRole("link", { name: "Télécharger le fichier" })).toHaveAttribute("href", `/api/v1/files/${"b".repeat(64)}`);
    expect(screen.getByText(/3,0 Mo/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "← SAÉ 1.01" })).toHaveAttribute("href", "/situations/x1");
  });

  it("test_contextualisation", async () => {
    const user = userEvent.setup();
    let body: unknown;
    mockApi(student, [trace()], {
      "PATCH /api/v1/traces/t1/": (config) => {
        body = config.data;
        return trace({ contextualization: { who: "En binôme", when: "", what: "", where: "" }, updated_at: "2026-12-10T10:00:00Z" });
      },
    });
    renderAt("/traces/t1");
    const who = await screen.findByLabelText("Qui ?");
    expect(screen.getByRole("heading", { level: 2, name: "Contextualisation à compléter" })).toBeInTheDocument();
    expect(who).toHaveAccessibleDescription("Seul ou en équipe ? Quelle était ma part du travail ?");
    await user.type(who, "En binôme");
    await user.click(screen.getByRole("button", { name: "Enregistrer la contextualisation" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Contextualisation enregistrée.");
    expect(body).toEqual({ contextualization: { who: "En binôme", when: "", what: "", where: "" } });
  });

  it("test_contextualisation_en_lecture_pour_l_equipe", async () => {
    mockApi(lead, [trace({ can_edit: false, contextualization: { who: "En binôme", when: "", what: "", where: "" } })]);
    renderAt("/traces/t1");
    expect(await screen.findByText("En binôme")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Enregistrer la contextualisation" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Modifier la trace" })).not.toBeInTheDocument();
  });

  it("test_erreur_de_contextualisation", async () => {
    const user = userEvent.setup();
    mockApi(student, [trace()], {
      "PATCH /api/v1/traces/t1/": () => {
        throw httpError(400, { contextualization: { who: ["2000 caractères au plus."] } });
      },
    });
    renderAt("/traces/t1");
    await user.click(await screen.findByRole("button", { name: "Enregistrer la contextualisation" }));
    expect(await screen.findByRole("alert")).toBeInTheDocument();
  });

  it("test_modification", async () => {
    const user = userEvent.setup();
    let body: unknown;
    mockApi(student, [trace()], {
      "PATCH /api/v1/traces/t1/": (config) => {
        body = config.data;
        return trace({ title: "Hacheur série" });
      },
    });
    renderAt("/traces/t1");
    await user.click(await screen.findByRole("button", { name: "Modifier la trace" }));
    const title = screen.getByLabelText("Titre");
    await user.clear(title);
    await user.type(title, "Hacheur série");
    await user.click(screen.getByRole("button", { name: "Enregistrer" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Hacheur série" })).toBeInTheDocument();
    expect(body).toEqual({ title: "Hacheur série", body: "J'ai câblé la carte.", url: "" });
  });

  it("test_modification_refusee_puis_annulee", async () => {
    const user = userEvent.setup();
    mockApi(student, [trace()], {
      "PATCH /api/v1/traces/t1/": () => {
        throw httpError(400, { non_field_errors: ["Ajoutez un texte, un lien ou au moins un fichier."] });
      },
    });
    renderAt("/traces/t1");
    await user.click(await screen.findByRole("button", { name: "Modifier la trace" }));
    await user.click(screen.getByRole("button", { name: "Enregistrer" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Ajoutez un texte");
    await user.click(screen.getByRole("button", { name: "Annuler" }));
    expect(screen.getByRole("button", { name: "Modifier la trace" })).toBeInTheDocument();
  });

  it("test_suppression_en_deux_temps", async () => {
    const user = userEvent.setup();
    const deleted: string[] = [];
    mockApi(student, [trace()], {
      "DELETE /api/v1/traces/t1/": (config) => {
        deleted.push(config.url!);
        return null;
      },
    });
    renderAt("/traces/t1");
    await user.click(await screen.findByRole("button", { name: "Supprimer" }));
    await user.click(screen.getByRole("button", { name: "Garder la trace" }));
    await user.click(screen.getByRole("button", { name: "Supprimer" }));
    await user.click(screen.getByRole("button", { name: "Confirmer la suppression" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Bibliothèque" })).toBeInTheDocument();
    expect(deleted).toEqual(["/api/v1/traces/t1/"]);
  });

  it("test_erreur_de_suppression", async () => {
    const user = userEvent.setup();
    mockApi(student, [trace()], {
      "DELETE /api/v1/traces/t1/": () => {
        throw httpError(403, { detail: "Action interdite." });
      },
    });
    renderAt("/traces/t1");
    await user.click(await screen.findByRole("button", { name: "Supprimer" }));
    await user.click(screen.getByRole("button", { name: "Confirmer la suppression" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Action interdite.");
  });

  it("test_trace_inaccessible", async () => {
    mockApi(student, []);
    renderAt("/traces/inconnue");
    expect(await screen.findByRole("alert", {}, { timeout: 4000 })).toHaveTextContent("n'existe pas ou ne vous est pas accessible");
  });
});

describe("outils des traces", () => {
  it("test_taille_lisible", () => {
    expect([512, 2048, 3 * 1024 * 1024].map(formatSize)).toEqual(["512 o", "2 Ko", "3,0 Mo"]);
  });
});

describe("ce qu'une trace montre", () => {
  const s1: Semester = { uuid: "s1", department: "GEII", academic_year: "2026-2027", number: 1, programme: "p1", groups: [] };
  const outcome = (uuid: string, code: string, text: string) => ({ uuid, code, text, source: "pn2027" as const });
  const competence = (uuid: string, number: number, short_name: string) => ({
    uuid,
    number,
    track: null,
    short_name,
    name: short_name,
    source: "pn2027" as const,
    components: [],
    professional_situations: [],
    levels: [],
  });
  const programme: Programme = {
    uuid: "p1",
    code: "GEII",
    name: "GEII",
    version: "PN 2027",
    status: "draft",
    notice: "",
    can_edit: false,
    tracks: [],
    competences: [
      {
        ...competence("c1", 1, "Concevoir"),
        components: [{ id: 7, code: "CE1.01", text: "En respectant les normes", source: "pn2022" }],
        professional_situations: [{ uuid: "sp1", code: "SP1.1", text: "Étude", source: "local" }],
        levels: [
          { uuid: "l1", number: 1, name: "", source: "pn2027", outcomes: [outcome("a1", "AC11.01", "Analyser")] },
          { uuid: "l2", number: 2, name: "", source: "pn2027", outcomes: [outcome("a2", "AC21.01", "Dimensionner")] },
        ],
      },
      competence("c3", 3, "Maintenir"), // pas de PAÉ : compétence pas encore ouverte
    ],
  };
  const portfolio: Portfolio = {
    uuid: "pf1",
    student: { uuid: "me", first_name: "Alice", last_name: "Martin" },
    competence: { uuid: "c1", number: 1, short_name: "Concevoir", name: "Concevoir" },
    level: 1,
    proof_count: 0,
    complete_count: 0,
    validated_count: 0,
    outcome_count: 1,
    proven_outcome_count: 0,
  };
  const referential = {
    "GET /api/v1/semesters/": () => page([s1]).data,
    "GET /api/v1/portfolios/": () => page([portfolio]).data,
    "GET /api/v1/programmes/p1/": () => programme,
  };

  beforeEach(() => vi.restoreAllMocks());

  it("test_depot_avec_ce_que_la_trace_montre", async () => {
    const user = userEvent.setup();
    let form: FormData | undefined;
    mockApi(student, [trace()], {
      ...referential,
      "POST /api/v1/traces/": (config) => {
        form = config.data as FormData;
        return trace();
      },
    });
    renderAt("/situations/x1");
    const deposit = await openDeposit(user);
    await user.type(within(deposit).getByLabelText("Titre"), "Mesures");
    await user.type(within(deposit).getByLabelText("Texte"), "Relevés");
    await user.click(within(deposit).getByText("Ce que cette trace montre (facultatif)"));
    await user.click(await within(deposit).findByText("1. Concevoir"));
    expect(within(deposit).queryByText(/AC21.01/)).not.toBeInTheDocument(); // niveau 2 : pas encore ouvert
    expect(within(deposit).queryByText(/Maintenir/)).not.toBeInTheDocument();
    await user.click(within(deposit).getByRole("checkbox", { name: /AC11.01/ }));
    await user.click(within(deposit).getByRole("checkbox", { name: /CE1.01/ }));
    await user.click(within(deposit).getByRole("checkbox", { name: /SP1.1/ }));
    expect(within(deposit).getByText("(3 choisis)")).toBeInTheDocument();
    await user.click(within(deposit).getByRole("button", { name: "Déposer la trace" }));
    await vi.waitFor(() => expect(form).toBeDefined());
    expect(form?.getAll("outcomes")).toEqual(["a1"]);
    expect(form?.getAll("components")).toEqual(["7"]);
    expect(form?.getAll("professional_situations")).toEqual(["sp1"]);
  });

  it("test_indiquer_ce_que_la_trace_montre", async () => {
    const user = userEvent.setup();
    let body: unknown;
    const shown = trace({ outcomes: [{ uuid: "a1", code: "AC11.01", text: "Analyser" }] });
    mockApi(student, [trace()], {
      ...referential,
      "PATCH /api/v1/traces/t1/": (config) => {
        body = config.data;
        return shown;
      },
    });
    renderAt("/traces/t1");
    const section = await screen.findByRole("region", { name: "Ce que cette trace montre" });
    expect(within(section).getByText("Aucun AC, CE ni situation professionnelle indiqué.")).toBeInTheDocument();
    await user.click(within(section).getByRole("button", { name: "Indiquer ce que la trace montre" }));
    await user.click(await within(section).findByText("1. Concevoir"));
    await user.click(within(section).getByRole("checkbox", { name: /AC11.01/ }));
    await user.click(within(section).getByRole("button", { name: "Enregistrer" }));
    expect(await within(section).findByText("AC11.01")).toBeInTheDocument();
    expect(body).toEqual({ outcomes: ["a1"], components: [], professional_situations: [] });
  });

  it("test_refus_puis_annulation_et_lecture_seule", async () => {
    const user = userEvent.setup();
    mockApi(student, [trace()], {
      ...referential,
      "PATCH /api/v1/traces/t1/": () => {
        throw httpError(400, { outcomes: ["Choisissez des AC de votre PAÉ (compétences et niveaux ouverts)."] });
      },
    });
    renderAt("/traces/t1");
    const section = await screen.findByRole("region", { name: "Ce que cette trace montre" });
    await user.click(within(section).getByRole("button", { name: "Indiquer ce que la trace montre" }));
    await user.click(await within(section).findByText("1. Concevoir"));
    await user.click(within(section).getByRole("checkbox", { name: /AC11.01/ }));
    await user.click(within(section).getByRole("button", { name: "Enregistrer" }));
    expect(await within(section).findByRole("alert")).toHaveTextContent("Choisissez des AC de votre PAÉ");
    await user.click(within(section).getByRole("button", { name: "Annuler" }));
    expect(within(section).getByRole("button", { name: "Indiquer ce que la trace montre" })).toBeInTheDocument();
  });

  it("test_lecture_pour_l_equipe", async () => {
    mockApi(lead, [
      trace({
        can_edit: false,
        components: [{ id: 7, code: "CE1.01", text: "En respectant les normes" }],
        professional_situations: [{ uuid: "sp1", code: "SP1.1", text: "Étude" }],
      }),
    ]);
    renderAt("/traces/t1");
    const section = await screen.findByRole("region", { name: "Ce que cette trace montre" });
    expect(section).toHaveTextContent("CE1.01 En respectant les normes");
    expect(section).toHaveTextContent("SP1.1 Étude");
    expect(within(section).queryByRole("button")).not.toBeInTheDocument();
  });
});
