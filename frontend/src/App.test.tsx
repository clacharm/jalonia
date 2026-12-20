import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { http } from "./lib/http";
import { renderAt } from "./test/render";

describe("application", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(http, "request").mockResolvedValue({ data: { status: "ok", database: "ok" } });
  });

  it("test_accueil_affiche_le_titre", async () => {
    renderAt("/");
    expect(await screen.findByRole("heading", { level: 1, name: "Jalonia" })).toBeInTheDocument();
    expect(await screen.findByText("État de l'API : disponible")).toBeInTheDocument();
    expect(document.title).toBe("Accueil · Jalonia");
  });

  it("test_lien_evitement_present", async () => {
    renderAt("/");
    const skip = await screen.findByRole("link", { name: "Aller au contenu" });
    expect(skip).toHaveAttribute("href", "#contenu");
    expect(document.getElementById("contenu")?.tagName).toBe("MAIN");
  });

  it("test_page_introuvable", async () => {
    renderAt("/nulle-part");
    expect(await screen.findByRole("heading", { level: 1, name: "Page introuvable" })).toBeInTheDocument();
  });
});
