import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Enrollment, Me, Programme, Semester, Situation } from "../lib/api/generated/model";
import { http } from "../lib/http";
import { apiErrorMessages, latestSemester, levelOfSemester } from "../lib/situations";
import { httpError, type RequestConfig } from "../test/http";
import { renderAt } from "../test/render";

const base: Me = {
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
const student = base;
const director: Me = {
  ...base,
  uuid: "dir",
  is_student: false,
  roles: [{ role: "director", department: "GEII", scope_type: "", scope_id: null }],
};

const s1: Semester = {
  uuid: "s1",
  department: "GEII",
  academic_year: "2026-2027",
  number: 1,
  programme: "p1",
  groups: [
    { uuid: "g1", kind: "td", name: "TD1" },
    { uuid: "g2", kind: "td", name: "TD2" },
  ],
};

const roster: Enrollment[] = [
  ["e1", "st1", "Martin", "Alice"],
  ["e2", "st2", "Durand", "Bruno"],
].map(([uuid, student, last_name, first_name]) => ({
  uuid: uuid!,
  student: { uuid: student!, last_name: last_name!, first_name: first_name!, email: `${student}@example.org` },
  semester: "s1",
  semester_label: "S1 · 2026-2027",
  track: null,
  groups: [],
  status: "active",
}));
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
      uuid: "c1",
      number: 1,
      track: null,
      short_name: "Concevoir",
      name: "Concevoir",
      source: "pn2027",
      components: [],
      professional_situations: [{ uuid: "sp1", code: "SP1.1", text: "Étude d'un système", source: "pn2027" }],
      levels: [
        { uuid: "l1", number: 1, name: "", source: "pn2027", outcomes: [{ uuid: "a1", code: "AC11.01", text: "Analyser", source: "pn2027" }] },
        { uuid: "l2", number: 2, name: "", source: "pn2027", outcomes: [{ uuid: "a2", code: "AC21.01", text: "Dimensionner", source: "pn2027" }] },
      ],
    },
  ],
};

function situation(overrides: Partial<Situation> = {}): Situation {
  return {
    uuid: "x1",
    kind: "sae",
    origin: "institutional",
    department: "GEII",
    semester: "s1",
    semester_label: "S1 · 2026-2027",
    owner: null,
    title: "SAÉ 1.01",
    description: "Câbler un tableau.",
    starts_on: "2026-10-01",
    ends_on: "2026-10-15",
    targeted_outcomes: ["a1"],
    outcomes: [{ uuid: "a1", code: "AC11.01", text: "Analyser" }],
    audience: null,
    can_edit: false,
    ...overrides,
  };
}

const page = (results: unknown[]) => ({ data: { count: results.length, next: null, previous: null, results } });

type Handler = (config: RequestConfig) => unknown;

function mockApi(me: Me, situations: Situation[], extra: Record<string, Handler> = {}) {
  const calls: RequestConfig[] = [];
  vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) => {
    calls.push(config);
    const key = `${config.method?.toUpperCase() ?? "GET"} ${config.url}`;
    if (extra[key]) return { data: await extra[key](config) };
    switch (config.url) {
      case "/api/v1/me":
        return { data: me };
      case "/api/v1/semesters/":
        return page([s1]);
      case "/api/v1/programmes/p1/":
        return { data: programme };
      case "/api/v1/situations/":
        return page(situations);
      case "/api/v1/enrollments/":
        return page(roster);
    }
    const found = situations.find((s) => config.url === `/api/v1/situations/${s.uuid}/`);
    if (found) return { data: found };
    throw httpError(404, { detail: "Introuvable." });
  });
  return calls;
}

describe("page des situations", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("test_sections_de_l_etudiant", async () => {
    const own = situation({ uuid: "x2", kind: "personal", origin: "personal", semester: null, semester_label: null, owner: { uuid: "me", first_name: "Alice", last_name: "Martin" }, title: "Bénévolat", outcomes: [] });
    mockApi(student, [situation(), own]);
    renderAt("/situations");
    const team = (await screen.findByRole("heading", { name: "Situations de mes semestres" })).closest("section")!;
    expect(within(team).getByRole("link", { name: "SAÉ 1.01" })).toHaveAttribute("href", "/situations/x1");
    expect(within(team).getByText(/SAÉ · S1 · 2026-2027 · du 01\/10\/2026 au 15\/10\/2026/)).toBeInTheDocument();
    expect(within(team).getByText("AC : AC11.01")).toBeInTheDocument();
    const mine = screen.getByRole("heading", { name: "Mes situations personnelles" }).closest("section")!;
    expect(within(mine).getByRole("link", { name: "Bénévolat" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Situations personnelles de mes étudiants" })).not.toBeInTheDocument();
    expect(document.title).toBe("Situations · Jalonia");
  });

  it("test_creation_situation_personnelle", async () => {
    const user = userEvent.setup();
    const created = situation({ uuid: "new", kind: "personal", origin: "personal", semester: null, title: "Club robotique", can_edit: true });
    let body: unknown;
    const calls = mockApi(student, [created], {
      "POST /api/v1/situations/": (config) => {
        body = config.data;
        return created;
      },
    });
    renderAt("/situations");
    await user.click(await screen.findByRole("button", { name: "Nouvelle situation personnelle" }));
    expect(screen.queryByLabelText("Semestre")).not.toBeInTheDocument();
    await user.type(screen.getByLabelText("Titre"), "Club robotique");
    await user.type(screen.getByLabelText("Contexte"), "Atelier du samedi");
    await user.type(screen.getByLabelText("Début"), "2026-10-01");
    expect(screen.queryByText(/AC21.01/)).not.toBeInTheDocument(); // niveau 2 : pas en S1
    await user.click(await screen.findByRole("checkbox", { name: /AC11.01/ }));
    await user.click(screen.getByRole("button", { name: "Créer la situation" }));

    expect(await screen.findByRole("heading", { level: 1, name: "Club robotique" })).toBeInTheDocument();
    expect(body).toEqual({
      kind: "personal",
      semester: null,
      title: "Club robotique",
      description: "Atelier du samedi",
      starts_on: "2026-10-01",
      ends_on: null,
      targeted_outcomes: ["a1"],
      professional_situations: [],
      audience_groups: [],
      audience_students: [],
    });
    expect(calls.some((c) => c.url === "/api/v1/situations/new/")).toBe(true);
  });

  it("test_validation_du_formulaire", async () => {
    const user = userEvent.setup();
    const calls = mockApi(student, []);
    renderAt("/situations");
    await user.click(await screen.findByRole("button", { name: "Nouvelle situation personnelle" }));
    await user.type(screen.getByLabelText("Début"), "2027-02-01");
    await user.type(screen.getByLabelText("Fin"), "2027-01-01");
    await user.click(screen.getByRole("button", { name: "Créer la situation" }));
    expect(await screen.findByText("Le titre est obligatoire.")).toBeInTheDocument();
    expect(screen.getByText("La fin précède le début.")).toBeInTheDocument();
    expect(calls.some((c) => c.method === "POST")).toBe(false);
    await user.click(screen.getByRole("button", { name: "Annuler" }));
    expect(screen.queryByLabelText("Titre")).not.toBeInTheDocument();
  });

  it("test_erreur_de_l_api", async () => {
    const user = userEvent.setup();
    mockApi(student, [], {
      "POST /api/v1/situations/": () => {
        throw httpError(400, { non_field_errors: ["Une situation personnelle exige une inscription en cours dans un département."] });
      },
    });
    renderAt("/situations");
    await user.click(await screen.findByRole("button", { name: "Nouvelle situation personnelle" }));
    await user.type(screen.getByLabelText("Titre"), "x");
    await user.click(screen.getByRole("button", { name: "Créer la situation" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("exige une inscription en cours");
  });

  it("test_creation_par_le_directeur", async () => {
    const user = userEvent.setup();
    const followed = situation({ uuid: "x3", kind: "personal", origin: "personal", semester: null, semester_label: null, owner: { uuid: "s", first_name: "Bruno", last_name: "Durand" }, title: "Job d'été" });
    let body: Record<string, unknown> = {};
    mockApi(director, [followed], {
      "POST /api/v1/situations/": (config) => {
        body = config.data as Record<string, unknown>;
        return situation({ uuid: "x3" });
      },
    });
    renderAt("/situations");
    expect(await screen.findByRole("heading", { name: "Situations personnelles de mes étudiants" })).toBeInTheDocument();
    expect(screen.getByText(/Bruno Durand/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Nouvelle situation" }));
    expect(screen.getAllByText("Choisissez d'abord un semestre.")).toHaveLength(3); // AC, situations professionnelles, public
    await user.type(screen.getByLabelText("Titre"), "Projet tutoré");
    await user.click(screen.getByRole("button", { name: "Créer la situation" }));
    expect(await screen.findByText("Choisissez le semestre.")).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Semestre"), "s1");
    await user.selectOptions(screen.getByLabelText("Type"), "project");
    await screen.findByRole("checkbox", { name: /AC11.01/ });
    await user.click(screen.getByRole("checkbox", { name: /SP1.1 Étude d'un système/ }));
    expect(screen.getByText(/Tous les étudiants du semestre voient cette situation/)).toBeInTheDocument();
    await user.click(screen.getByRole("checkbox", { name: "TD1" }));
    await user.type(await screen.findByLabelText("Filtrer par nom"), "dur");
    expect(screen.queryByRole("checkbox", { name: "Martin Alice" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("checkbox", { name: "Durand Bruno" }));
    expect(screen.getByText(/Seuls les étudiants des groupes cochés/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Créer la situation" }));
    await screen.findByRole("heading", { level: 1 });
    expect(body).toMatchObject({
      kind: "project",
      semester: "s1",
      title: "Projet tutoré",
      professional_situations: ["sp1"],
      audience_groups: ["g1"],
      audience_students: ["st2"],
    });
  });

  it("test_lien_d_en_tete", async () => {
    mockApi(student, []);
    renderAt("/");
    expect(await screen.findByRole("link", { name: "Situations" })).toHaveAttribute("href", "/situations");
  });
});

describe("page d'une situation", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("test_detail_sans_droit_de_modifier", async () => {
    mockApi(student, [situation()]);
    renderAt("/situations/x1");
    expect(await screen.findByRole("heading", { level: 1, name: "SAÉ 1.01" })).toBeInTheDocument();
    expect(screen.getByText("Câbler un tableau.")).toBeInTheDocument();
    expect(within(screen.getByRole("region", { name: "AC visés" })).getByText("AC11.01")).toBeInTheDocument();
    expect(screen.getByText("01/10/2026")).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: "Configuration" })).not.toBeInTheDocument();
    expect(document.title).toBe("SAÉ 1.01 · Jalonia");
  });

  it("test_modification", async () => {
    const user = userEvent.setup();
    const current = situation({ can_edit: true, starts_on: null, ends_on: null, outcomes: [] });
    let body: Record<string, unknown> = {};
    mockApi(director, [current], {
      "PATCH /api/v1/situations/x1/": (config) => {
        body = config.data as Record<string, unknown>;
        return { ...current, title: "SAÉ 1.01 bis" };
      },
    });
    renderAt("/situations/x1");
    expect(await screen.findByText("Aucun AC indiqué.")).toBeInTheDocument();
    await user.click(await screen.findByRole("tab", { name: "Configuration" }));
    await vi.waitFor(() => expect(screen.getByLabelText("Semestre")).toHaveValue("s1"));
    await user.clear(screen.getByLabelText("Titre"));
    await user.type(screen.getByLabelText("Titre"), "SAÉ 1.01 bis");
    await user.click(screen.getByRole("button", { name: "Enregistrer" }));
    expect(await screen.findByRole("heading", { level: 1, name: "SAÉ 1.01 bis" })).toBeInTheDocument();
    expect(screen.getByText("Modifications enregistrées.")).toHaveAttribute("role", "status");
    expect(body).toMatchObject({ kind: "sae", semester: "s1", title: "SAÉ 1.01 bis", targeted_outcomes: ["a1"] });
  });

  it("test_public_affiche_et_repris_dans_le_formulaire", async () => {
    const user = userEvent.setup();
    let body: Record<string, unknown> = {};
    const audience = { groups: [{ uuid: "g1", name: "TD1" }], students: [{ uuid: "st2", first_name: "Bruno", last_name: "Durand" }] };
    mockApi(director, [situation({ can_edit: true, audience })], {
      "PATCH /api/v1/situations/x1/": (config) => {
        body = config.data as Record<string, unknown>;
        return situation({ can_edit: true, audience });
      },
    });
    renderAt("/situations/x1");
    const section = await screen.findByRole("region", { name: "Public" });
    expect(section).toHaveTextContent("Groupes : TD1");
    expect(section).toHaveTextContent("Étudiants : Bruno Durand");
    await user.click(screen.getByRole("tab", { name: "Configuration" }));
    expect(screen.getByRole("checkbox", { name: "TD1" })).toBeChecked();
    expect(await screen.findByRole("checkbox", { name: "Durand Bruno" })).toBeChecked();
    await user.click(screen.getByRole("checkbox", { name: "TD1" }));
    await user.click(screen.getByRole("button", { name: "Enregistrer" }));
    await vi.waitFor(() => expect(body).toMatchObject({ audience_groups: [], audience_students: ["st2"] }));
  });

  it("test_public_de_tout_le_semestre", async () => {
    mockApi(director, [situation({ audience: { groups: [], students: [] } })]);
    renderAt("/situations/x1");
    expect(await screen.findByRole("region", { name: "Public" })).toHaveTextContent("Tous les étudiants du semestre.");
  });

  it("test_erreur_de_modification_puis_annulation", async () => {
    const user = userEvent.setup();
    mockApi(director, [situation({ can_edit: true })], {
      "PATCH /api/v1/situations/x1/": () => {
        throw httpError(403, { detail: "Vous ne pouvez pas placer cet objet ici." });
      },
    });
    renderAt("/situations/x1");
    await user.click(await screen.findByRole("tab", { name: "Configuration" }));
    await user.click(screen.getByRole("button", { name: "Enregistrer" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Vous ne pouvez pas placer cet objet ici.");
    await user.click(screen.getByRole("button", { name: "Annuler" }));
    expect(screen.getByRole("tab", { name: "Présentation" })).toHaveAttribute("aria-selected", "true");
  });

  it("test_suppression_en_deux_temps", async () => {
    const user = userEvent.setup();
    const deleted: string[] = [];
    mockApi(student, [situation({ can_edit: true })], {
      "DELETE /api/v1/situations/x1/": (config) => {
        deleted.push(config.url!);
        return null;
      },
    });
    renderAt("/situations/x1?onglet=configuration");
    await user.click(await screen.findByRole("button", { name: "Supprimer" }));
    await user.click(screen.getByRole("button", { name: "Garder la situation" }));
    expect(deleted).toEqual([]);
    await user.click(screen.getByRole("button", { name: "Supprimer" }));
    await user.click(screen.getByRole("button", { name: "Confirmer la suppression" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Situations" })).toBeInTheDocument();
    expect(deleted).toEqual(["/api/v1/situations/x1/"]);
  });

  it("test_erreur_de_suppression", async () => {
    const user = userEvent.setup();
    mockApi(student, [situation({ can_edit: true })], {
      "DELETE /api/v1/situations/x1/": () => {
        throw httpError(403, { detail: "Action interdite." });
      },
    });
    renderAt("/situations/x1?onglet=configuration");
    await user.click(await screen.findByRole("button", { name: "Supprimer" }));
    await user.click(screen.getByRole("button", { name: "Confirmer la suppression" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Action interdite.");
  });

  it("test_situation_inaccessible", async () => {
    mockApi(student, []);
    renderAt("/situations/inconnue");
    expect(await screen.findByRole("alert", {}, { timeout: 4000 })).toHaveTextContent("n'existe pas ou ne vous est pas accessible");
  });
});

describe("outils des situations", () => {
  it("test_niveau_et_semestre_le_plus_recent", () => {
    expect([1, 2, 3, 4, 5, 6].map(levelOfSemester)).toEqual([1, 1, 2, 2, 3, 3]);
    const s3 = { ...s1, uuid: "s3", number: 3 };
    const next = { ...s1, uuid: "n1", academic_year: "2027-2028" };
    expect(latestSemester([s1, s3])?.uuid).toBe("s3");
    expect(latestSemester([s3, next, s1])?.uuid).toBe("n1");
    expect(latestSemester([])).toBeUndefined();
  });

  it("test_messages_d_erreur", () => {
    expect(apiErrorMessages(httpError(400, { title: ["Requis."], kind: ["Inconnu."] }))).toEqual(["Requis.", "Inconnu."]);
    expect(apiErrorMessages(httpError(400, ["Refusé."]))).toEqual(["Refusé."]);
    expect(apiErrorMessages(httpError(500, "panne"))).toEqual(["L'enregistrement a échoué. Réessayez plus tard."]);
    expect(apiErrorMessages(httpError(400, { count: 3 }))).toEqual(["L'enregistrement a échoué. Réessayez plus tard."]);
    expect(apiErrorMessages(new Error("réseau"))).toEqual(["L'enregistrement a échoué. Réessayez plus tard."]);
  });
});
