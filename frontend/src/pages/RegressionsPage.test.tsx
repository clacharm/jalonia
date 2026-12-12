import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Me, Regression } from "../lib/api/generated/model";
import { http } from "../lib/http";
import { httpError, type RequestConfig } from "../test/http";
import { renderAt } from "../test/render";

const judge: Me = {
  uuid: "j1",
  username: "t.roux",
  first_name: "Thomas",
  last_name: "Roux",
  email: "",
  is_student: false,
  dev_login: false,
  tracks: [],
  roles: [{ role: "competence_lead", department: "GEII", scope_type: "competence", scope_id: "c2" }],
  departments: [],
};
const student: Me = { ...judge, uuid: "s1", is_student: true, roles: [] };

function regression(overrides: Partial<Regression> = {}): Regression {
  return {
    id: 7,
    student: { uuid: "s1", first_name: "Franck", last_name: "Barthelemy" },
    situation: { uuid: "x1", title: "SAÉ 1.02", kind: "sae" },
    assessors: [{ uuid: "l1", first_name: "Nadia", last_name: "Benali" }],
    published_at: "2026-12-10T10:00:00Z",
    outcome: { uuid: "o1", code: "AC12.01", text: "Appliquer une procédure d'essais", level: 1 },
    competence: "Vérifier",
    level: "in_progress",
    regression_from: "acquired",
    comment: "Procédure non suivie.",
    regression_decision: "pending",
    regression_note: "",
    decided_by: null,
    regression_decided_at: null,
    can_decide: true,
    ...overrides,
  };
}

const page = (results: unknown[]) => ({ data: { count: results.length, next: null, previous: null, results } });

function mockApi(me: Me, pending: Regression[], decided: Regression[], extra: Record<string, (c: RequestConfig) => unknown> = {}) {
  vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) => {
    const key = `${config.method?.toUpperCase() ?? "GET"} ${config.url}`;
    if (extra[key]) return { data: await extra[key](config) };
    if (config.url === "/api/v1/me") return { data: me };
    if (config.url === "/api/v1/regressions/") {
      return page((config.params as { pending: boolean }).pending ? pending : decided);
    }
    throw httpError(404, { detail: "Introuvable." });
  });
}

describe("régressions", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("test_lien_avec_le_nombre_en_attente", async () => {
    mockApi(judge, [regression()], []);
    renderAt("/regressions");
    const nav = await screen.findByRole("navigation", { name: "Navigation principale" });
    expect(await within(nav).findByRole("link", { name: "Régressions 1 en attente" })).toHaveAttribute("href", "/regressions");
  });

  it("test_pas_de_lien_pour_un_etudiant", async () => {
    mockApi(student, [], []);
    renderAt("/");
    const nav = await screen.findByRole("navigation", { name: "Navigation principale" });
    await within(nav).findByRole("link", { name: "Mon PAÉ" });
    expect(within(nav).queryByRole("link", { name: /Régressions/ })).not.toBeInTheDocument();
  });

  it("test_page_reservee", async () => {
    mockApi(student, [], []);
    renderAt("/regressions");
    expect(
      await screen.findByText("Cette page est réservée aux responsables de compétence et à la direction des études."),
    ).toBeInTheDocument();
  });

  it("test_annuler_une_regression_avec_motif", async () => {
    const user = userEvent.setup();
    let body: unknown;
    mockApi(judge, [regression()], [], {
      "POST /api/v1/regressions/7/decide/": (config) => {
        body = config.data;
        return regression({ regression_decision: "overruled", can_decide: false });
      },
    });
    renderAt("/regressions");
    const pending = await screen.findByRole("region", { name: "À trancher (1)" });
    expect(pending).toHaveTextContent("Acquis → En cours d'acquisition, SAÉ 1.02, publiée le 10/12/2026 par Nadia Benali");
    expect(pending).toHaveTextContent("Commentaire de l'évaluateur : Procédure non suivie.");
    const save = within(pending).getByRole("button", { name: "Enregistrer la décision" });
    expect(save).toBeDisabled();
    await user.click(within(pending).getByRole("radio", { name: /Annuler la régression \(le niveau acquis est rétabli\)/ }));
    expect(within(pending).getByText("Motif (obligatoire)")).toBeInTheDocument();
    expect(save).toBeDisabled();
    await user.type(within(pending).getByRole("textbox"), "Panne du banc.");
    expect(save).toBeEnabled();
    await user.click(save);
    await vi.waitFor(() => expect(body).toEqual({ decision: "overruled", note: "Panne du banc." }));
  });

  it("test_erreur_de_decision_affichee", async () => {
    const user = userEvent.setup();
    mockApi(judge, [regression()], [], {
      "POST /api/v1/regressions/7/decide/": () => {
        throw httpError(400, { detail: ["Cette régression est déjà tranchée."] });
      },
    });
    renderAt("/regressions");
    await user.click(await screen.findByRole("radio", { name: /Maintenir la régression/ }));
    await user.click(screen.getByRole("button", { name: "Enregistrer la décision" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Cette régression est déjà tranchée.");
  });

  it("test_tranchees_et_lecture_seule", async () => {
    const director: Me = { ...judge, roles: [{ role: "director", department: "GEII", scope_type: "", scope_id: null }] };
    mockApi(director, [regression({ can_decide: false })], [
      regression({
        id: 8,
        regression_decision: "upheld",
        decided_by: { uuid: "j1", first_name: "Thomas", last_name: "Roux" },
        regression_decided_at: "2026-12-11T09:00:00Z",
        regression_note: "Évaluation justifiée.",
        can_decide: false,
      }),
    ]);
    renderAt("/regressions");
    const pending = await screen.findByRole("region", { name: "À trancher (1)" });
    expect(pending).toHaveTextContent("En attente de la décision du responsable de la compétence.");
    expect(within(pending).queryByRole("button")).not.toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Tranchées" })).toHaveTextContent(
      "Maintenue par Thomas Roux le 11/12/2026 : Évaluation justifiée.",
    );
  });
});
