import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { FollowedGroup, Me, Semester } from "../lib/api/generated/model";
import { http } from "../lib/http";
import { httpError, type RequestConfig } from "../test/http";
import { renderAt } from "../test/render";

const teacher: Me = {
  uuid: "t1",
  username: "c.dumas",
  first_name: "Claire",
  last_name: "Dumas",
  email: "",
  is_student: false,
  dev_login: false,
  tracks: [],
  roles: [{ role: "situation_lead", department: "GEII", scope_type: "situation", scope_id: "x1" }],
  departments: [],
};
const s3: Semester = {
  uuid: "sem3",
  department: "GEII",
  academic_year: "2026-2027",
  number: 3,
  programme: "p1",
  groups: [
    { uuid: "g-tp3b", kind: "tp", name: "TP3B" },
    { uuid: "g-td3", kind: "td", name: "TD3" },
    { uuid: "g-tp3a", kind: "tp", name: "TP3A" },
  ],
};
const empty: Semester = { ...s3, uuid: "sem5", number: 5, groups: [] };
const tp3a: FollowedGroup = { uuid: "g-tp3a", kind: "tp", name: "TP3A", semester: "sem3", semester_label: "S3 · 2026-2027 · GEII" };

function mockApi(me: Me, onPut: (config: RequestConfig) => unknown) {
  vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) => {
    if (config.method?.toUpperCase() === "PUT") return { data: await onPut(config) };
    switch (config.url) {
      case "/api/v1/me":
        return { data: me };
      case "/api/v1/semesters/":
        return { data: { count: 2, next: null, previous: null, results: [empty, s3] } };
      case "/api/v1/me/groups":
        return { data: [tp3a] };
    }
    throw httpError(404, { detail: "Introuvable." });
  });
}

describe("mes groupes", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("test_cocher_et_enregistrer", async () => {
    const user = userEvent.setup();
    let sent: unknown;
    mockApi(teacher, (config) => {
      sent = config.data;
      return [tp3a, { uuid: "g-td3", kind: "td", name: "TD3", semester: "sem3", semester_label: "S3 · 2026-2027 · GEII" }];
    });
    renderAt("/mes-groupes");
    const semester = await screen.findByRole("group", { name: "S3 · 2026-2027 · GEII" });
    expect(screen.queryByRole("group", { name: /S5/ })).not.toBeInTheDocument();
    expect(within(semester).getAllByRole("checkbox").map((c) => c.parentElement?.textContent)).toEqual(["TD3", "TP3A", "TP3B"]);
    expect(within(semester).getByRole("checkbox", { name: "TP3A" })).toBeChecked();
    const submit = screen.getByRole("button", { name: "Enregistrer mes groupes" });
    expect(submit).toBeDisabled();

    await user.click(within(semester).getByRole("checkbox", { name: "TD3" }));
    await user.click(submit);
    await vi.waitFor(() => expect(sent).toEqual({ groups: ["g-tp3a", "g-td3"] }));
    expect(await screen.findByRole("status")).toHaveTextContent("Groupes enregistrés.");
    expect(within(semester).getByRole("checkbox", { name: "TD3" })).toBeChecked();
    expect(document.title).toBe("Mes groupes · Jalonia");
  });

  it("test_erreur_puis_etudiant", async () => {
    const user = userEvent.setup();
    mockApi(teacher, () => {
      throw httpError(400, { groups: ["Groupe inconnu ou hors de vos départements."] });
    });
    renderAt("/mes-groupes");
    await user.click(await screen.findByRole("checkbox", { name: "TP3B" }));
    await user.click(screen.getByRole("button", { name: "Enregistrer mes groupes" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("hors de vos départements");
  });

  it("test_reserve_aux_enseignants", async () => {
    mockApi({ ...teacher, is_student: true, roles: [] }, () => null);
    renderAt("/mes-groupes");
    expect(await screen.findByText("Cette page est réservée aux enseignants.")).toBeInTheDocument();
  });
});
