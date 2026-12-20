import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Grid, GridVersion, Me } from "../lib/api/generated/model";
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
  roles: [{ role: "situation_lead", department: "GEII", scope_type: "situation", scope_id: "s1" }],
  departments: [{ uuid: "d1", code: "GEII", name: "Génie électrique" }],
};
const claire = { uuid: "t1", first_name: "Claire", last_name: "Dumas" };

const v1: GridVersion = {
  uuid: "v1",
  grid: "g1",
  grid_title: "Grille SAÉ 3.01",
  number: 1,
  note: "Première version.",
  content: {
    criteria: [
      { key: "result", label: "Résultat", question: "Ça marche ?", mode: "levels", block: "transversal", descriptors: { acquired: "Conforme au besoin" }, expected: { level_2: "Besoin précisé" } },
      { key: "adaptability", label: "Capacité d'adaptation", mode: "levels" },
    ],
    dimensions: [],
    observables: [{ outcome: "AC21.01", criteria: [{ key: "capteur", label: "Capteur étalonné", mode: "binary" }] }],
  },
  created_by: claire,
  created_at: "2026-12-01T10:00:00Z",
  published_at: "2026-12-02T10:00:00Z",
  published_by: claire,
  previous: null,
  can_edit: false,
};
const v2: GridVersion = {
  ...v1,
  uuid: "v2",
  number: 2,
  note: "",
  content: { ...v1.content, criteria: [v1.content.criteria![0]!] },
  published_at: null,
  published_by: null,
  previous: "v1",
  can_edit: true,
};
const summary = (v: GridVersion) => ({
  uuid: v.uuid,
  number: v.number,
  note: v.note ?? "",
  created_by: v.created_by,
  created_at: v.created_at,
  published_at: v.published_at,
  published_by: v.published_by,
});
const grid: Grid = {
  uuid: "g1",
  department: "d1",
  situation: "s1",
  situation_detail: { uuid: "s1", title: "SAÉ 3.01", kind: "sae" },
  title: "Grille SAÉ 3.01",
  description: "",
  author: claire,
  is_default: false,
  derived_from: { grid: "g0", title: "Grille multi-SAÉ", version: "v0", number: 1 },
  versions: [summary(v1), summary(v2)],
  current_version: "v1",
  draft_version: "v2",
  can_edit: true,
  can_delete: false,
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
};
const defaultGrid: Grid = {
  ...grid,
  uuid: "g0",
  situation: null,
  situation_detail: null,
  title: "Grille multi-SAÉ",
  author: null,
  is_default: true,
  derived_from: null,
  versions: [summary({ ...v1, uuid: "v0", created_by: null, published_by: null })],
  current_version: "v0",
  draft_version: null,
  can_edit: false,
};

type Handler = (config: RequestConfig) => unknown;

function mockApi(routes: Record<string, unknown>, writes: Record<string, Handler> = {}, me: Me = teacher) {
  const spy = vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) => {
    const method = config.method?.toUpperCase() ?? "GET";
    const key = `${method} ${config.url}`;
    if (method !== "GET") {
      const handler = writes[key];
      if (!handler) throw httpError(405);
      return { data: await handler(config) };
    }
    if (config.url === "/api/v1/me") return { data: me };
    if (config.url === "/api/v1/situations/")
      return { data: { count: 1, next: null, previous: null, results: [{ uuid: "s1", department: "GEII", title: "SAÉ 3.01" }] } };
    if (config.url && config.url in routes) return { data: routes[config.url] };
    throw httpError(404, { detail: "Introuvable." });
  });
  return spy;
}

describe("grilles d'évaluation", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("test_liste_et_nouvelle_grille", async () => {
    const user = userEvent.setup();
    let sent: unknown;
    mockApi(
      { "/api/v1/grids/": [defaultGrid, grid], "/api/v1/grids/g9/": { ...grid, uuid: "g9", title: "Grille du S3", versions: [] } },
      {
        "POST /api/v1/grids/": (config) => {
          sent = config.data;
          return { ...grid, uuid: "g9" };
        },
      },
    );
    renderAt("/grilles");
    expect(await screen.findByRole("link", { name: "Grille multi-SAÉ" })).toBeInTheDocument();
    expect(screen.getByText("Par défaut")).toBeInTheDocument();
    expect(screen.getByText("Livrée avec Jalonia")).toBeInTheDocument();
    expect(screen.getByText("Version 1, version 2 en brouillon")).toBeInTheDocument();
    expect(screen.getByText(/SAÉ 3.01\. Par Claire Dumas, d'après « Grille multi-SAÉ » v1/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Grilles" })).toHaveAttribute("aria-current", "page");

    await user.click(screen.getByRole("button", { name: "Nouvelle grille" }));
    const form = screen.getByRole("form", { name: "Nouvelle grille" });
    await user.type(within(form).getByLabelText("Titre"), "Grille du S3");
    expect(within(form).getByLabelText("Partir de")).toHaveValue("v0");
    await user.click(within(form).getByRole("button", { name: "Créer la grille" }));
    expect(sent).toEqual({ title: "Grille du S3", department: "d1", from_version: "v0" });
    expect(await screen.findByRole("heading", { name: "Grille du S3", level: 1 })).toBeInTheDocument();
  });

  it("test_pages_reservees_aux_enseignants", async () => {
    const student: Me = { ...teacher, is_student: true, roles: [] };
    mockApi({ "/api/v1/grids/": [defaultGrid] }, {}, student);
    const { unmount } = renderAt("/grilles");
    expect(await screen.findByText("Cette page est réservée aux enseignants.")).toBeInTheDocument();
    unmount();
    renderAt("/grilles/g1");
    expect(await screen.findByText("Cette page est réservée aux enseignants.")).toBeInTheDocument();
  });

  it("test_liste_vide_de_sae_et_deriver", async () => {
    const user = userEvent.setup();
    let sent: unknown;
    mockApi(
      { "/api/v1/grids/": [defaultGrid], "/api/v1/grids/g0/": defaultGrid, "/api/v1/grid-versions/v0/": { ...v1, uuid: "v0" } },
      {
        "POST /api/v1/grids/": (config) => {
          sent = config.data;
          return defaultGrid;
        },
      },
    );
    renderAt("/grilles");
    expect(await screen.findByText(/Aucune grille de SAÉ/)).toBeInTheDocument();
    await user.click(screen.getByRole("link", { name: "Grille multi-SAÉ" }));
    expect(await screen.findByText("Grille par défaut du département. Livrée avec Jalonia.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Nouvelle version" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Dériver pour une SAÉ" }));
    const form = screen.getByRole("form", { name: "Partir de « Grille multi-SAÉ »" });
    expect(within(form).queryByLabelText("Partir de")).not.toBeInTheDocument();
    await user.selectOptions(await within(form).findByLabelText("SAÉ"), "s1");
    await user.click(within(form).getByRole("button", { name: "Créer la grille" }));
    expect(sent).toEqual({ title: "Grille multi-SAÉ (copie)", situation: "s1", from_version: "v0" });
  });

  it("test_historique_et_version_en_lecture", async () => {
    const user = userEvent.setup();
    mockApi({ "/api/v1/grids/g1/": grid, "/api/v1/grid-versions/v1/": v1, "/api/v1/grid-versions/v2/": v2 });
    renderAt("/grilles/g1?version=v1");
    const history = await screen.findByRole("navigation", { name: "Historique des versions" });
    const items = within(history).getAllByRole("link");
    expect(items.map((a) => a.textContent)).toEqual(["v2BrouillonSans note", "v1Publiée le 02/12/2026 par Claire DumasPremière version."]);
    expect(items[1]).toHaveAttribute("aria-current", "page");
    expect(await screen.findByRole("heading", { name: "Version 1" })).toBeInTheDocument();
    expect(screen.getByText("Publiée le 02/12/2026 par Claire Dumas. Elle ne change plus.")).toBeInTheDocument();
    const table = screen.getByRole("table", { name: "Critères transversaux" });
    expect(within(table).getByRole("rowheader", { name: /Résultat/ })).toHaveTextContent("Niveau 2 : Besoin précisé");
    expect(within(table).getByText("Conforme au besoin")).toBeInTheDocument();
    expect(screen.getByText("Capteur étalonné")).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: /Ce qui change/ })).not.toBeInTheDocument();
    expect(screen.getByText(/Une nouvelle version est en brouillon/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "« Grille multi-SAÉ », version 1" })).toHaveAttribute("href", "/grilles/g0?version=v0");

    // Le brouillon s'ouvre depuis l'historique, avec ce qui change depuis la version 1.
    await user.click(items[0]!);
    const changes = await screen.findByRole("region", { name: "Ce qui change depuis la version 1" });
    expect(changes).toHaveTextContent("Retrait Critère Capacité d'adaptation");
  });

  it("test_modifier_puis_publier_le_brouillon", async () => {
    const user = userEvent.setup();
    const patches: unknown[] = [];
    let published = false;
    mockApi(
      { "/api/v1/grids/g1/": grid, "/api/v1/grid-versions/v1/": v1, "/api/v1/grid-versions/v2/": v2 },
      {
        "PATCH /api/v1/grid-versions/v2/": (config) => {
          patches.push(config.data);
          return v2;
        },
        "POST /api/v1/grid-versions/v2/publish/": () => {
          published = true;
          return { ...v2, published_at: "2026-12-12T10:00:00Z" };
        },
      },
    );
    renderAt("/grilles/g1");
    const form = await screen.findByRole("form", { name: "Brouillon de la version 2" });
    const save = within(form).getByRole("button", { name: "Enregistrer le brouillon" });
    expect(save).toBeDisabled();

    await user.type(within(form).getByLabelText("Ce qui change dans cette version"), "Sans l'adaptation.");
    await user.type(within(form).getByPlaceholderText("Intitulé du nouveau critère"), "Mesure");
    await user.click(within(form).getByRole("button", { name: "Ajouter le critère" }));
    await user.selectOptions(within(form).getAllByLabelText("Bloc")[1]!, "specific");
    await user.selectOptions(within(form).getAllByLabelText("Notation")[1]!, "scale");
    await user.type(within(form).getByLabelText("Libellé bas"), "Faux");
    await user.type(within(form).getByLabelText("Libellé haut"), "Juste");
    await user.click(within(form).getByRole("button", { name: "Monter Mesure" }));
    await user.type(within(form).getByPlaceholderText("Nouvel observable pour AC21.01"), "Documenté");
    await user.click(within(form).getByRole("button", { name: "Ajouter l'observable" }));
    await user.click(within(form).getByRole("button", { name: "Retirer l'observable Capteur étalonné de AC21.01" }));
    await user.type(within(form).getByPlaceholderText("Code de l'AC, par exemple AC11.01"), "ac22.01");
    await user.click(within(form).getByRole("button", { name: "Ajouter l'AC" }));
    await user.type(within(form).getByPlaceholderText("Intitulé de la nouvelle dimension"), "Preuve");
    await user.click(within(form).getByRole("button", { name: "Ajouter la dimension" }));
    expect(within(form).getByText("Modifications non enregistrées")).toBeInTheDocument();

    await user.click(save);
    expect(await within(form).findByText("Brouillon enregistré")).toBeInTheDocument();
    expect(patches[0]).toEqual({
      note: "Sans l'adaptation.",
      content: {
        criteria: [
          { key: "mesure", label: "Mesure", block: "specific", mode: "scale", scale: { min: 0, max: 10, min_label: "Faux", max_label: "Juste" } },
          v1.content.criteria![0],
        ],
        dimensions: [{ key: "preuve", label: "Preuve" }],
        observables: [
          { outcome: "AC21.01", criteria: [{ key: "documente", label: "Documenté", mode: "binary", scale: null }] },
          { outcome: "AC22.01", criteria: [] },
        ],
      },
    });

    // Publier demande confirmation ; une modification en cours est enregistrée d'abord.
    await user.type(within(form).getByLabelText("Ce qui change dans cette version"), " Et la mesure.");
    await user.click(within(form).getByRole("button", { name: "Publier la version 2" }));
    const confirm = within(form).getByRole("group", { name: "Confirmer la publication" });
    await user.click(within(confirm).getByRole("button", { name: "Annuler" }));
    expect(published).toBe(false);
    await user.click(within(form).getByRole("button", { name: "Publier la version 2" }));
    await user.click(within(form).getByRole("button", { name: "Oui, publier" }));
    await vi.waitFor(() => expect(published).toBe(true));
    expect(patches).toHaveLength(2);
  });

  it("test_erreurs_abandon_et_titre", async () => {
    const user = userEvent.setup();
    let abandoned = false;
    let renamed: unknown;
    mockApi(
      { "/api/v1/grids/g1/": grid, "/api/v1/grid-versions/v1/": v1, "/api/v1/grid-versions/v2/": v2 },
      {
        "POST /api/v1/grid-versions/v2/publish/": () => {
          throw httpError(400, { content: { criteria: { 0: { scale: ["Un curseur a des bornes."] } } } });
        },
        "DELETE /api/v1/grid-versions/v2/": () => {
          abandoned = true;
          return null;
        },
        "PATCH /api/v1/grids/g1/": (config) => {
          renamed = config.data;
          return grid;
        },
      },
    );
    renderAt("/grilles/g1");
    const form = await screen.findByRole("form", { name: "Brouillon de la version 2" });
    await user.click(within(form).getByRole("button", { name: "Publier la version 2" }));
    await user.click(within(form).getByRole("button", { name: "Oui, publier" }));
    expect(await within(form).findByRole("alert")).toHaveTextContent("Un curseur a des bornes.");

    await user.click(within(form).getByRole("button", { name: "Annuler" }));
    await user.click(within(form).getByRole("button", { name: "Retirer Résultat" }));
    await user.click(within(form).getByRole("button", { name: "Abandonner ce brouillon" }));
    await user.click(within(form).getByRole("button", { name: "Garder le brouillon" }));
    await user.click(within(form).getByRole("button", { name: "Abandonner ce brouillon" }));
    await user.click(within(form).getByRole("button", { name: "Oui, abandonner" }));
    await vi.waitFor(() => expect(abandoned).toBe(true));

    await user.click(screen.getByRole("button", { name: "Modifier le titre" }));
    const titleForm = screen.getByRole("form", { name: "Titre et description de la grille" });
    await user.clear(within(titleForm).getByLabelText("Titre"));
    await user.type(within(titleForm).getByLabelText("Titre"), "Grille 3.01");
    await user.click(within(titleForm).getByRole("button", { name: "Enregistrer" }));
    await vi.waitFor(() => expect(renamed).toEqual({ title: "Grille 3.01", description: "" }));
  });

  it("test_brouillon_d_un_autre_en_lecture", async () => {
    mockApi({
      "/api/v1/grids/g1/": { ...grid, can_edit: false, versions: [summary(v2)], current_version: null, previous: null },
      "/api/v1/grid-versions/v2/": { ...v2, can_edit: false, previous: null },
    });
    renderAt("/grilles/g1");
    expect(await screen.findByRole("heading", { name: "Version 2, brouillon" })).toBeInTheDocument();
    expect(screen.getByText("Commencée le 01/12/2026 par Claire Dumas.")).toBeInTheDocument();
    expect(screen.queryByRole("form")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Copier" })).not.toBeInTheDocument();
    expect(screen.getByRole("table", { name: "Critères transversaux" })).toBeInTheDocument();
  });

  it("test_grille_introuvable_et_suppression", async () => {
    const user = userEvent.setup();
    let deleted = false;
    const fresh: Grid = { ...grid, can_delete: true, versions: [summary(v2)], current_version: null, derived_from: null, situation: null, situation_detail: null };
    mockApi(
      { "/api/v1/grids/g1/": fresh, "/api/v1/grid-versions/v2/": { ...v2, number: 1, previous: null, content: {} }, "/api/v1/grids/": [] },
      {
        "DELETE /api/v1/grids/g1/": () => {
          deleted = true;
          return null;
        },
      },
    );
    renderAt("/grilles/g1");
    expect(await screen.findByText("Grille du département. Par Claire Dumas.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Abandonner ce brouillon" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Supprimer la grille" }));
    await user.click(screen.getByRole("button", { name: "Garder la grille" }));
    await user.click(screen.getByRole("button", { name: "Supprimer la grille" }));
    await user.click(screen.getByRole("button", { name: "Oui, supprimer" }));
    expect(await screen.findByRole("heading", { name: "Grilles d'évaluation" })).toBeInTheDocument();
    expect(deleted).toBe(true);
  });
});
