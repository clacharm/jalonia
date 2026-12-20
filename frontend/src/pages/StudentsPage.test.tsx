import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { currentAcademicYear } from "../lib/academicYear";
import type { Enrollment, ImportReport, Me, Semester } from "../lib/api/generated/model";
import { http } from "../lib/http";
import { httpError, type RequestConfig } from "../test/http";
import { renderAt } from "../test/render";

const director: Me = {
  uuid: "u1",
  username: "dir",
  first_name: "Dana",
  last_name: "Directrice",
  email: "dir@example.org",
  is_student: false,
  dev_login: false,
  tracks: [],
  roles: [{ role: "director", department: "GEII", scope_type: "", scope_id: null }],
  departments: [{ uuid: "d1", code: "GEII", name: "GEII" }],
};
const referent: Me = { ...director, roles: [{ role: "pae_referent", department: "GEII", scope_type: "", scope_id: null }] };
const student: Me = { ...director, is_student: true, roles: [] };

const semesters: Semester[] = [
  { uuid: "s1", department: "GEII", academic_year: "2026-2027", number: 1, programme: "p1", groups: [] },
  { uuid: "s3", department: "GEII", academic_year: "2026-2027", number: 3, programme: "p1", groups: [] },
];
const enrollments: Record<string, Enrollment[]> = {
  s1: [
    {
      uuid: "e1",
      student: { uuid: "a", last_name: "Martin", first_name: "Alice", email: "alice@example.org" },
      semester: "s1",
      semester_label: "S1 · 2026-2027",
      track: null,
      groups: ["TD1", "TP1A"],
      status: "active",
    },
  ],
  s3: [
    {
      uuid: "e2",
      student: { uuid: "b", last_name: "Leroy", first_name: "David", email: "david@example.org" },
      semester: "s3",
      semester_label: "S3 · 2026-2027",
      track: "ESE",
      groups: ["TD1"],
      status: "active",
    },
  ],
};

function report(overrides: Partial<ImportReport> = {}): ImportReport {
  return {
    dry_run: true,
    applied: false,
    rows: 2,
    students_created: 2,
    students_updated: 0,
    enrollments_created: 2,
    enrollments_updated: 0,
    enrollments_unchanged: 0,
    enrollments_archived: 0,
    semesters_created: 1,
    groups_created: 3,
    rejected: [],
    ...overrides,
  };
}

const page = (results: unknown[]) => ({ data: { count: results.length, next: null, previous: null, results } });

function mockApi(me: Me, importReply?: (dryRun: boolean) => Promise<{ data: ImportReport }>) {
  const posts: FormData[] = [];
  vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) => {
    switch (config.url) {
      case "/api/v1/me":
        return { data: me };
      case "/api/v1/semesters/":
        return page(semesters);
      case "/api/v1/enrollments/":
        return page(enrollments[(config.params as { semester: string }).semester] ?? []);
      case "/api/v1/departments/GEII/student-imports": {
        const form = config.data as FormData;
        posts.push(form);
        return importReply!(form.get("dry_run") === "true");
      }
      default:
        throw new Error(`URL inattendue ${config.url}`);
    }
  });
  return posts;
}

async function chooseFile(user: ReturnType<typeof userEvent.setup>) {
  const file = new File(["PK"], "etudiants.xlsx", { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
  await user.upload(await screen.findByLabelText("Fichier Excel ou CSV"), file);
}

describe("page des étudiants", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("test_verification_puis_import", async () => {
    const user = userEvent.setup();
    const posts = mockApi(director, async (dryRun) => ({ data: report({ dry_run: dryRun, applied: !dryRun }) }));
    renderAt("/etudiants");
    expect(await screen.findByRole("heading", { level: 2, name: "Importer les étudiants (GEII)" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Importer" })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Télécharger le modèle Excel" })).toHaveAttribute(
      "href",
      "/api/v1/departments/GEII/student-imports/template",
    );

    await chooseFile(user);
    await user.click(screen.getByRole("button", { name: "Vérifier le fichier" }));
    expect(await screen.findByText(/Fichier vérifié : aucune erreur/)).toBeInTheDocument();
    expect(posts[0]?.get("academic_year")).toBe(currentAcademicYear());
    expect(posts[0]?.get("archive_missing")).toBe("false");

    await user.click(screen.getByRole("button", { name: "Importer" }));
    expect(await screen.findByText("Import terminé.")).toBeInTheDocument();
    expect(posts[1]?.get("dry_run")).toBe("false");
    expect(screen.queryByRole("button", { name: "Importer" })).not.toBeInTheDocument();
  });

  it("test_lignes_rejetees", async () => {
    const user = userEvent.setup();
    mockApi(director, async () => ({
      data: report({ rejected: [{ line: 3, reasons: ["NIP invalide (4 à 20 chiffres)", "nom manquant"] }] }),
    }));
    renderAt("/etudiants");
    await chooseFile(user);
    await user.click(await screen.findByLabelText("Archiver les inscrits absents du fichier"));
    await user.click(screen.getByRole("button", { name: "Vérifier le fichier" }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("1 ligne(s) rejetée(s) : rien n'a été importé");
    expect(within(alert).getByRole("cell", { name: "3" })).toBeInTheDocument();
    expect(alert).toHaveTextContent("NIP invalide (4 à 20 chiffres) ; nom manquant");
    expect(screen.queryByRole("button", { name: "Importer" })).not.toBeInTheDocument();
  });

  it("test_modifier_l_annee_annule_la_verification", async () => {
    const user = userEvent.setup();
    mockApi(director, async () => ({ data: report() }));
    renderAt("/etudiants");
    await chooseFile(user);
    await user.click(screen.getByRole("button", { name: "Vérifier le fichier" }));
    await screen.findByRole("button", { name: "Importer" });
    await user.type(screen.getByLabelText("Année universitaire"), "x");
    expect(screen.queryByRole("button", { name: "Importer" })).not.toBeInTheDocument();
  });

  it.each([
    [400, { detail: "Colonne(s) manquante(s) : nip." }, "Colonne(s) manquante(s) : nip."],
    [400, { academic_year: ["Format invalide."] }, "Année universitaire : Format invalide."],
    [403, {}, "réservé au directeur des études"],
    [500, {}, "L'import a échoué"],
  ])("test_erreur_%i", async (status, data, message) => {
    const user = userEvent.setup();
    mockApi(director, async () => {
      throw httpError(status, data);
    });
    renderAt("/etudiants");
    await chooseFile(user);
    await user.click(screen.getByRole("button", { name: "Vérifier le fichier" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(message);
  });

  it("test_liste_par_semestre", async () => {
    const user = userEvent.setup();
    mockApi(referent);
    renderAt("/etudiants");
    expect(await screen.findByRole("link", { name: "Martin" })).toHaveAttribute("href", "/etudiants/a");
    expect(screen.getByRole("cell", { name: "TD1, TP1A" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /Importer/ })).not.toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Semestre"), "s3");
    expect(await screen.findByRole("cell", { name: "Leroy" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "ESE" })).toBeInTheDocument();
    expect(document.title).toBe("Étudiants · Jalonia");
  });

  it("test_aucun_semestre", async () => {
    vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) =>
      config.url === "/api/v1/me" ? { data: student } : page([]),
    );
    renderAt("/etudiants");
    expect(await screen.findByText("Aucun semestre visible pour l'instant.")).toBeInTheDocument();
  });

  it("test_lien_d_en_tete_selon_le_role", async () => {
    mockApi(referent);
    const { unmount } = renderAt("/");
    expect(await screen.findByRole("link", { name: "Étudiants" })).toHaveAttribute("href", "/etudiants");
    unmount();
    vi.restoreAllMocks();
    vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) =>
      config.url === "/api/v1/me" ? { data: student } : { data: { status: "ok", database: "ok" } },
    );
    renderAt("/");
    await screen.findByRole("link", { name: "Référentiel" });
    expect(screen.queryByRole("link", { name: "Étudiants" })).not.toBeInTheDocument();
  });
});

describe("année universitaire", () => {
  it("test_annee_en_cours", () => {
    expect(currentAcademicYear(new Date(2026, 11, 10))).toBe("2026-2027");
    expect(currentAcademicYear(new Date(2027, 2, 1))).toBe("2026-2027");
    expect(currentAcademicYear(new Date(2027, 7, 20))).toBe("2027-2028");
  });
});
