import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Me } from "../../lib/api/generated/model";
import { http } from "../../lib/http";
import { createQueryClient } from "../../lib/queryClient";
import type { RequestConfig } from "../../test/http";
import { renderAt } from "../../test/render";
import { TraceSoftSkills } from "./TraceSoftSkills";

const director: Me = {
  uuid: "d1",
  username: "dir",
  first_name: "Paul",
  last_name: "Durand",
  email: "",
  is_student: false,
  dev_login: false,
  tracks: [],
  roles: [{ role: "director", department: "GEII", scope_type: "", scope_id: "" }],
  departments: [],
};

const skill = (uuid: string, name: string, order: number, archived_at: string | null = null) => ({
  uuid,
  department: "GEII",
  name,
  description: "",
  order,
  archived_at,
});

function mockApi(routes: Record<string, unknown>) {
  const calls: RequestConfig[] = [];
  vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) => {
    calls.push(config);
    const key = Object.keys(routes).find((url) => config.url === url);
    return { data: key ? routes[key] : config.data };
  });
  return calls;
}

const sent = (calls: RequestConfig[], method: string, url: string) =>
  calls.filter((c) => c.url === url && c.method?.toUpperCase() === method).map((c) => c.data);

beforeEach(() => vi.restoreAllMocks());

describe("Savoir-être", () => {
  it("test_le_directeur_tient_la_grille", async () => {
    const user = userEvent.setup();
    const calls = mockApi({
      "/api/v1/me": director,
      "/api/v1/presentations/": [],
      "/api/v1/soft-skills/": [skill("s1", "Rigueur", 0), skill("s2", "Travail en équipe", 1), skill("s3", "Ponctualité", 2, "2026-12-01T10:00:00Z")],
    });
    renderAt("/portfolio-entreprise");
    const grid = await screen.findByRole("region", { name: "Grille de savoir-être · GEII" });
    await within(grid).findByRole("form", { name: "Savoir-être : Rigueur" });
    expect(calls.find((c) => c.url === "/api/v1/soft-skills/")?.params).toEqual({ department: "GEII", archived: true });

    await user.type(within(grid).getByLabelText("Nom du nouveau savoir-être"), "Autonomie");
    await user.click(within(grid).getByRole("button", { name: "Ajouter" }));
    expect(sent(calls, "POST", "/api/v1/soft-skills/")).toEqual([{ department: "GEII", name: "Autonomie", description: "", order: 3 }]);

    const rigour = within(grid).getByRole("form", { name: "Savoir-être : Rigueur" });
    await user.click(within(rigour).getByRole("button", { name: "Descendre" }));
    expect(sent(calls, "PATCH", "/api/v1/soft-skills/s1/")).toEqual([{ order: 1 }]);
    expect(sent(calls, "PATCH", "/api/v1/soft-skills/s2/")).toEqual([{ order: 0 }]);
    await user.click(within(rigour).getByRole("button", { name: "Archiver" }));
    expect(sent(calls, "PATCH", "/api/v1/soft-skills/s1/")).toContainEqual({ archived: true });
    expect(within(grid).getByText("Archivés (1)")).toBeInTheDocument();
  });

  it("test_l_etudiant_etiquette_sa_trace", async () => {
    const user = userEvent.setup();
    const calls = mockApi({
      "/api/v1/trace-soft-skills/t1/": {
        soft_skills: [{ uuid: "s3", name: "Ponctualité", description: "" }],
        available: [
          { uuid: "s1", name: "Rigueur", description: "" },
          { uuid: "s2", name: "Travail en équipe", description: "Coopérer." },
        ],
      },
    });
    render(
      <QueryClientProvider client={createQueryClient()}>
        <TraceSoftSkills trace="t1" editable />
      </QueryClientProvider>,
    );
    const form = await screen.findByRole("form", { name: "Savoir-être de la trace" });
    expect(within(form).getByRole("checkbox", { name: "Ponctualité" })).toBeChecked(); // archivé mais posé : gardé
    await user.click(within(form).getByRole("checkbox", { name: "Travail en équipe" }));
    await user.click(within(form).getByRole("button", { name: "Enregistrer" }));
    expect(sent(calls, "PUT", "/api/v1/trace-soft-skills/t1/")).toEqual([{ soft_skills: ["s3", "s2"] }]);
  });

  it("test_un_lecteur_voit_les_etiquettes", async () => {
    mockApi({ "/api/v1/trace-soft-skills/t1/": { soft_skills: [{ uuid: "s1", name: "Rigueur", description: "" }], available: [] } });
    render(
      <QueryClientProvider client={createQueryClient()}>
        <TraceSoftSkills trace="t1" editable={false} />
      </QueryClientProvider>,
    );
    expect(await screen.findByText("Rigueur")).toBeInTheDocument();
    expect(screen.queryByRole("form")).not.toBeInTheDocument();
  });
});
