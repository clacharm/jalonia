import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { FinalBlock, FinalPart, FinalPortfolio, FinalRequest, FinalRosterEntry, FinalTarget, Jury, JuryPart, Me } from "../lib/api/generated/model";
import { formatDeadline } from "../lib/finals";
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
const referent: Me = { ...student, uuid: "t1", is_student: false, roles: [{ role: "pae_referent", department: "GEII", scope_type: "", scope_id: "" }] };
const director: Me = { ...referent, roles: [{ role: "director", department: "GEII", scope_type: "", scope_id: "" }] };

const competence = (n: number) => ({ uuid: `c${n}`, number: n, short_name: `C${n}`, name: `Compétence ${n} (intitulé)`, track: null });
const later = "2027-01-15T22:59:00Z";
const past = "2026-12-01T22:59:00Z";

const CRITERIA_ORDER = ["result", "approach", "justification", "critical", "adaptation"] as const;

/** Vue jury telle que le serveur la calcule ; vide par défaut. */
function jury(codes: readonly string[], extra: Partial<JuryPart> = {}): JuryPart {
  return {
    proofs: [],
    outcomes: codes.map((code) => ({ code, proofs: [] })),
    covered: 0,
    criteria: CRITERIA_ORDER.map((criterion) => ({ criterion, block: null })),
    complements: [],
    ...extra,
  };
}

function block(extra: Partial<FinalBlock>): FinalBlock {
  return { id: 0, kind: "text", order: 0, text: "", criterion: "", caption: "", proof: null, trace: null, image: null, ...extra };
}

const proofBlock = block({
  id: 10,
  kind: "proof",
  proof: {
    uuid: "p1",
    title: "Banc de test validé",
    state: "validated",
    analysis: { why: "Mesures conformes au cahier des charges.", how: "", mine: "" },
    outcomes: ["AC22.01"],
    traces: [{ uuid: "t1", title: "Protocole", kind: "text", body: "", url: "", captured_at: past, situation: "SAÉ 3.01", files: [] }],
  },
});

function final(extra: Partial<FinalPortfolio> = {}): FinalPortfolio {
  return {
    uuid: "f1",
    request: { uuid: "r1", title: "PAÉ final", instructions: "Une page par compétence.", due_at: later },
    student: { uuid: "s1", first_name: "Chloé", last_name: "Martin" },
    state: "draft",
    submitted_at: null,
    extended_until: null,
    deadline: later,
    is_open: true,
    template: "guided",
    templates: "guided",
    parts: [
      {
        id: 1,
        competence: competence(2),
        order: 0,
        outcomes: [
          { uuid: "o1", code: "AC22.01", text: "Identifier les tests", level: 2, current: "acquired" },
          { uuid: "o2", code: "AC22.02", text: "Mettre en œuvre un protocole", level: 2, current: "" },
        ],
        blocks: [],
        available_proofs: [
          { uuid: "p1", title: "Banc de test validé", state: "validated" },
          { uuid: "p2", title: "Rapport en attente", state: "submitted" },
        ],
        jury: jury(["AC22.01", "AC22.02"]),
        assessment: null,
      },
      {
        id: 2,
        competence: competence(4),
        order: 1,
        outcomes: [],
        blocks: [block({ id: 20, kind: "text", text: "Déjà écrit." })],
        available_proofs: [],
        jury: jury([], { complements: [20] }),
        assessment: null,
      },
    ],
    events: [],
    can_edit: true,
    can_unlock: false,
    read_from: "live",
    snapshot_at: null,
    can_assess: false,
    decides: true,
    grade_rule: null,
    ...extra,
  };
}

const request: FinalRequest = {
  uuid: "r1",
  semester: "sem3",
  semester_label: "GEII S3 2026-2027",
  title: "PAÉ final",
  instructions: "",
  competences: [],
  competence_details: [competence(2), competence(4)],
  due_at: past,
  templates: "choice",
  can_edit: false,
  started: true,
  created_at: "2026-11-01T10:00:00Z",
};

const roster: FinalRosterEntry[] = [
  { student: { uuid: "s1", first_name: "Chloé", last_name: "Martin" }, final: "f1", status: "submitted", submitted_at: past, deadline: past, late: false, can_unlock: true, jury: "j1", jury_name: "Jury A" },
  { student: { uuid: "s2", first_name: "Hugo", last_name: "Petit" }, final: null, status: "not_started", submitted_at: null, deadline: past, late: true, can_unlock: true, jury: null, jury_name: "" },
];

const targets: FinalTarget[] = [{ semester: "sem3", name: "GEII S3 2026-2027", competences: [1, 2, 3, 4].map(competence) }];

const colleague = { uuid: "t2", first_name: "Paul", last_name: "Durand" };

const juryA: Jury = {
  uuid: "j1",
  request: "r1",
  request_title: "PAÉ final",
  name: "Jury A",
  deadline: "2027-01-20",
  members: [],
  finals: [{ uuid: "f1", student: { uuid: "s1", first_name: "Chloé", last_name: "Martin" }, state: "submitted", submitted_at: past, readable: true, parts: 2, assessed: 1 }],
  candidates: [colleague],
  can_edit: true,
  created_at: past,
};

function mockApi(me: Me, state: { final?: FinalPortfolio; requests?: FinalRequest[]; juries?: Jury[] } = {}) {
  const calls: RequestConfig[] = [];
  vi.spyOn(http, "request").mockImplementation(async (config: RequestConfig) => {
    calls.push(config);
    const post = config.method?.toUpperCase() === "POST";
    if (config.url === "/api/v1/me") return { data: me };
    if (config.url === "/api/v1/finals/" && !post) return { data: state.final ? [state.final] : [] };
    if (config.url === "/api/v1/finals/f1/") return { data: state.final };
    const action = config.url?.match(/^\/api\/v1\/finals\/f1\/([a-z-]+)\/$/)?.[1];
    if (post && state.final && action && action !== "submit" && action !== "unlock") {
      const data = (config.data ?? {}) as Record<string, unknown>;
      const edit = (fn: (p: FinalPart) => readonly FinalBlock[]) => {
        state.final = { ...state.final!, parts: state.final!.parts.map((p) => ({ ...p, blocks: fn(p) })) };
      };
      const mine = (p: FinalPart) => p.id === data.part;
      if (action === "set-template") state.final = { ...state.final, template: data.template as FinalPortfolio["template"] };
      if (action === "add-block")
        edit((p) => (mine(p) ? [...p.blocks, data.kind === "proof" ? { ...proofBlock, id: 99 } : block({ id: 99, kind: data.kind as FinalBlock["kind"], text: String(data.text ?? "") })] : p.blocks));
      if (action === "set-criterion")
        edit((p) => (mine(p) ? [...p.blocks.filter((b) => b.criterion !== data.criterion), block({ id: 98, kind: "criterion", criterion: data.criterion as FinalBlock["criterion"], text: String(data.text) })] : p.blocks));
      if (action === "remove-block") edit((p) => p.blocks.filter((b) => b.id !== data.block));
      if (action === "update-block") edit((p) => p.blocks.map((b) => (b.id === data.block ? { ...b, text: String(data.text) } : b)));
      if (action === "move-block")
        edit((p) => {
          const moving = p.blocks.find((b) => b.id === data.block);
          if (!moving) return p.blocks;
          const rest = p.blocks.filter((b) => b !== moving);
          rest.splice(data.position as number, 0, moving);
          return rest;
        });
      return { data: state.final };
    }
    if (config.url === "/api/v1/finals/f1/submit/" && state.final) {
      state.final = { ...state.final, state: "submitted", submitted_at: "2026-12-12T15:00:00Z", can_edit: false };
      return { data: state.final };
    }
    if (config.url === "/api/v1/traces/") return { data: { count: 1, next: null, previous: null, results: [{ uuid: "t1", title: "Protocole" }] } };
    if (config.url === "/api/v1/final-requests/" && !post) return { data: state.requests ?? [request] };
    if (config.url === "/api/v1/juries/" && !post) return { data: state.juries ?? [] };
    if (config.url?.startsWith("/api/v1/juries/")) return { data: juryA };
    if (config.url === "/api/v1/departments/GEII/jury-grade")
      return { data: config.method?.toUpperCase() === "PUT" ? config.data : { enabled: false, scale: 20, coefficient: 1, minimum: null } };
    if (config.url === "/api/v1/final-requests/r1/roster/") return { data: roster };
    if (config.url === "/api/v1/final-requests/targets/") return { data: me === director ? targets : [] };
    return { data: state.final ?? {} };
  });
  return calls;
}

const patched = (calls: RequestConfig[], url: string) => calls.find((c) => c.url === url && c.method?.toUpperCase() === "PATCH")?.data;
const sent = (calls: RequestConfig[], url: string, method: string) => calls.find((c) => c.url === url && c.method?.toUpperCase() === method)?.data;
const posted = (calls: RequestConfig[], url: string) => calls.find((c) => c.url === url && c.method?.toUpperCase() === "POST")?.data;

beforeEach(() => vi.restoreAllMocks());

describe("PAÉ final", () => {
  it("test_l_etudiant_redige_puis_remet", async () => {
    const user = userEvent.setup();
    const calls = mockApi(student, { final: final() });
    renderAt("/pae-final");
    const nav = await screen.findByRole("navigation", { name: "Navigation principale" });
    expect(await within(nav).findByRole("link", { name: "PAÉ final" })).toHaveAttribute("href", "/pae-final");

    const doc = await screen.findByRole("article", { name: "PAÉ final" });
    expect(within(doc).getByText("Une page par compétence.")).toBeInTheDocument();
    expect(within(doc).getByText(/À remettre avant le/)).toBeInTheDocument();
    expect(within(doc).getByText("Document guidé")).toBeInTheDocument();

    // Trame guidée : les AC avec leur état, les preuves, la synthèse selon les 5 critères.
    const acs = within(doc).getByRole("region", { name: "Apprentissages critiques, Compétence 2 : C2" });
    expect(within(acs).getByText(/Identifier les tests/).closest("li")).toHaveTextContent("(Acquis)");
    expect(within(acs).getByText(/Mettre en œuvre/).closest("li")).toHaveTextContent("(pas encore évalué)");

    const proofs = within(doc).getByRole("region", { name: "Preuves, Compétence 2 : C2" });
    expect(within(proofs).getByRole("option", { name: "Rapport en attente (soumise : pas encore validée)" })).toBeDisabled();
    await user.selectOptions(within(proofs).getByLabelText("Preuve à insérer"), "p1");
    await user.click(within(proofs).getByRole("button", { name: "Insérer la preuve" }));
    expect(posted(calls, "/api/v1/finals/f1/add-block/")).toEqual({ part: 1, kind: "proof", proof: "p1" });
    expect(await within(proofs).findByText("Mesures conformes au cahier des charges.")).toBeInTheDocument();
    expect(within(proofs).getByText("Traces : Protocole (SAÉ 3.01)")).toBeInTheDocument();

    const synthesis = within(doc).getByRole("region", { name: "Synthèse selon les 5 critères, Compétence 2 : C2" });
    expect(within(synthesis).getAllByRole("textbox")).toHaveLength(5);
    await user.type(within(synthesis).getByLabelText("Résultat"), "Ma démarche.");
    await user.click(within(synthesis).getByRole("button", { name: "Enregistrer : Résultat" }));
    expect(posted(calls, "/api/v1/finals/f1/set-criterion/")).toEqual({ part: 1, criterion: "result", text: "Ma démarche." });
    expect(await within(synthesis).findByText("Enregistré")).toBeInTheDocument();

    // Compléments : un texte en fin de partie.
    const extras = within(doc).getByRole("region", { name: "Compléments, Compétence 2 : C2" });
    await user.click(within(extras).getByRole("button", { name: "Texte" }));
    await user.type(within(extras).getByLabelText("Texte"), "Un mot de plus.");
    await user.click(within(extras).getByRole("button", { name: "Ajouter" }));
    expect(calls.filter((c) => c.url === "/api/v1/finals/f1/add-block/").at(-1)?.data).toEqual({ part: 1, kind: "text", text: "Un mot de plus." });
    expect(await within(extras).findByText("Un mot de plus.")).toBeInTheDocument();

    // Remise en deux temps.
    await user.click(within(doc).getByRole("button", { name: "Remettre mon PAÉ final" }));
    await user.click(within(doc).getByRole("button", { name: "Annuler" }));
    await user.click(within(doc).getByRole("button", { name: "Remettre mon PAÉ final" }));
    await user.click(within(doc).getByRole("button", { name: "Confirmer la remise" }));
    expect(await within(doc).findByText(/^Remis le 12\/12\/2026/)).toBeInTheDocument();
    expect(within(doc).queryByRole("textbox")).not.toBeInTheDocument();
    expect(within(doc).getByText("Ma démarche.")).toBeInTheDocument();
    expect(within(doc).queryByRole("button", { name: /Retirer/ })).not.toBeInTheDocument();
  });

  it("test_trame_libre_au_choix", async () => {
    const user = userEvent.setup();
    const base = final({ templates: "choice" });
    const blocks = [
      block({ id: 1, kind: "heading", text: "Ma station" }),
      block({ id: 2, kind: "quote", text: "Mesurer, c'est savoir." }),
      block({ id: 3, kind: "image", caption: "La carte", image: { sha256: "a".repeat(64), width: 40, height: 40 } }),
      block({ id: 4, kind: "criterion", criterion: "critical", text: "Trop lent." }),
    ];
    const calls = mockApi(student, { final: { ...base, parts: [{ ...base.parts[0]!, blocks }] } });
    renderAt("/pae-final");
    const doc = await screen.findByRole("article", { name: "PAÉ final" });
    await user.click(within(doc).getByRole("radio", { name: "Document libre" }));
    expect(posted(calls, "/api/v1/finals/f1/set-template/")).toEqual({ template: "free" });
    expect(await within(doc).findByRole("button", { name: "Monter la citation Mesurer, c'est savoir." })).toBeInTheDocument();
    expect(within(doc).getByRole("img", { name: "La carte" })).toHaveAttribute("src", `/api/v1/files/${"a".repeat(64)}/thumb/1024`);
    expect(within(doc).getByRole("heading", { name: "Retour critique" })).toBeInTheDocument();

    await user.click(within(doc).getByRole("button", { name: "Descendre le titre Ma station" }));
    expect(posted(calls, "/api/v1/finals/f1/move-block/")).toEqual({ block: 1, position: 1 });
    await user.click(await within(doc).findByRole("button", { name: "Modifier le titre Ma station" }));
    const input = within(doc).getByLabelText("Texte du bloc");
    await user.clear(input);
    await user.type(input, "Ma station météo");
    await user.click(within(doc).getByRole("button", { name: "Enregistrer" }));
    expect(posted(calls, "/api/v1/finals/f1/update-block/")).toEqual({ block: 1, text: "Ma station météo" });
    await user.click(await within(doc).findByRole("button", { name: "Modifier l'image La carte" }));
    await user.click(within(doc).getByRole("button", { name: "Annuler" }));
    await user.click(within(doc).getByRole("button", { name: "Retirer la citation Mesurer, c'est savoir." }));
    expect(posted(calls, "/api/v1/finals/f1/remove-block/")).toEqual({ block: 2 });

    // Ajouter une image, puis une réponse à un critère pas encore traité.
    const bar = within(doc).getByRole("group", { name: "Ajouter un bloc à la compétence 2" });
    await user.click(within(bar).getByRole("button", { name: "Image" }));
    const file = new File(["png"], "carte.png", { type: "image/png" });
    await user.upload(within(doc).getByLabelText("Image (JPEG, PNG, WebP)"), file);
    await user.type(within(doc).getByLabelText("Légende (facultative)"), "Vue de dessus");
    await user.click(within(doc).getByRole("button", { name: "Insérer l'image" }));
    const form = posted(calls, "/api/v1/finals/f1/add-image/") as FormData;
    expect([form.get("part"), (form.get("file") as File).name, form.get("caption")]).toEqual(["1", "carte.png", "Vue de dessus"]);

    await user.click(within(bar).getByRole("button", { name: "Critère" }));
    const criterion = within(doc).getByLabelText("Critère");
    expect(within(criterion).queryByRole("option", { name: "Retour critique" })).not.toBeInTheDocument();
    await user.selectOptions(criterion, "adaptation");
    await user.type(within(doc).getByLabelText("Réponse"), "J'ai changé de capteur.");
    await user.click(within(doc).getByRole("button", { name: "Ajouter" }));
    expect(posted(calls, "/api/v1/finals/f1/set-criterion/")).toEqual({ part: 1, criterion: "adaptation", text: "J'ai changé de capteur." });

    // Trace de la bibliothèque.
    await user.click(within(bar).getByRole("button", { name: "Trace" }));
    await user.selectOptions(await within(doc).findByLabelText("Trace de votre bibliothèque"), "t1");
    await user.click(within(doc).getByRole("button", { name: "Insérer la trace" }));
    expect(calls.filter((c) => c.url === "/api/v1/finals/f1/add-block/").at(-1)?.data).toEqual({ part: 1, kind: "trace", trace: "t1" });
  });

  it("test_lecture_par_l_equipe", async () => {
    const trace = block({
      id: 5,
      kind: "trace",
      caption: "Mon premier essai",
      trace: {
        uuid: "t1",
        title: "Oscillogramme",
        kind: "photo",
        body: "Signal propre.",
        url: "https://example.org/mesure",
        captured_at: past,
        situation: "SAÉ 3.01",
        files: [{ id: 1, sha256: "b".repeat(64), mime: "image/png", size: 10, width: 40, height: 40, caption: "" }],
      },
    });
    const part = { ...final().parts[0]!, available_proofs: [], blocks: [proofBlock, trace, block({ id: 6, kind: "criterion", criterion: "result", text: "Ça mesure." }), block({ id: 7, kind: "trace", trace: null })] };
    mockApi(referent, { final: final({ state: "submitted", submitted_at: past, can_edit: false, parts: [part, { ...final().parts[1]!, blocks: [] }] }) });
    renderAt("/pae-final/f1");
    const doc = await screen.findByRole("article", { name: "PAÉ final de Chloé Martin" });
    expect(within(doc).getByText("Signal propre.")).toBeInTheDocument();
    expect(within(doc).getByRole("img", { name: "Image de la trace Oscillogramme" })).toBeInTheDocument();
    expect(within(doc).getByRole("link", { name: "https://example.org/mesure" })).toBeInTheDocument();
    expect(within(doc).getByText("Mon premier essai")).toBeInTheDocument();
    expect(within(doc).getByText("Trace supprimée depuis.")).toBeInTheDocument();
    expect(within(doc).getByText("Ça mesure.")).toBeInTheDocument();
    expect(within(doc).getByText("Synthèse pas encore rédigée.")).toBeInTheDocument();
    expect(within(doc).getByText("Aucune preuve insérée.")).toBeInTheDocument();
    expect(within(doc).queryByRole("textbox")).not.toBeInTheDocument();
  });

  it("test_vue_jury_d_un_document_remis", async () => {
    const trace = block({ id: 5, kind: "trace", trace: { ...proofBlock.proof!.traces[0]!, title: "Oscillogramme", body: "Signal propre." } });
    const answer = block({ id: 6, kind: "criterion", criterion: "result", text: "Ça mesure." });
    const part: FinalPart = {
      ...final().parts[0]!,
      available_proofs: [],
      blocks: [trace, answer, proofBlock],
      jury: jury(["AC22.01", "AC22.02"], {
        proofs: [10],
        outcomes: [
          { code: "AC22.01", proofs: [10] },
          { code: "AC22.02", proofs: [] },
        ],
        covered: 1,
        criteria: CRITERIA_ORDER.map((criterion) => ({ criterion, block: criterion === "result" ? 6 : null })),
        complements: [5],
      }),
    };
    mockApi(referent, {
      final: final({ state: "submitted", submitted_at: past, can_edit: false, read_from: "snapshot", snapshot_at: past, parts: [part] }),
    });
    renderAt("/pae-final/f1");
    const doc = await screen.findByRole("article", { name: "PAÉ final de Chloé Martin" });
    expect(within(doc).getByText(/Document tel que remis le/)).toBeInTheDocument();
    expect(within(doc).getByRole("link", { name: "page web (HTML)" })).toHaveAttribute("href", "/api/v1/finals/f1/export/?as=html&view=template");

    await userEvent.click(within(doc).getByRole("radio", { name: "Vue jury" }));
    expect(within(doc).getByText("Exporter en vue jury :")).toBeInTheDocument();
    expect(within(doc).getByRole("link", { name: "texte (Markdown)" })).toHaveAttribute("href", "/api/v1/finals/f1/export/?as=markdown&view=jury");
    expect(within(doc).getByRole("button", { name: "document PDF" })).toBeInTheDocument();
    expect(within(doc).getByText("1 AC sur 2 couverts par une preuve.")).toBeInTheDocument();
    expect(within(doc).getByRole("columnheader", { name: "État à la remise" })).toBeInTheDocument();
    const covered = within(doc).getByRole("row", { name: /AC22\.01/ });
    expect(within(covered).getByText("Acquis")).toBeInTheDocument();
    expect(within(covered).getByText("P1")).toBeInTheDocument();
    const uncovered = within(doc).getByRole("row", { name: /AC22\.02/ });
    expect(within(uncovered).getByText("pas encore évalué")).toBeInTheDocument();
    expect(within(uncovered).getByText("Aucune preuve")).toBeInTheDocument();

    const proofs = within(doc).getByRole("region", { name: "Preuves, Compétence 2 : C2" });
    expect(within(proofs).getByText("Banc de test validé")).toBeInTheDocument();
    const synthesis = within(doc).getByRole("region", { name: "Synthèse selon les 5 critères, Compétence 2 : C2" });
    expect(within(synthesis).getByText("Ça mesure.")).toBeInTheDocument();
    expect(within(synthesis).getAllByText("Non rédigé.")).toHaveLength(4);
    const complements = within(doc).getByRole("region", { name: "Compléments, Compétence 2 : C2" });
    expect(within(complements).getByText("Signal propre.")).toBeInTheDocument();
    expect(within(doc).queryByRole("button", { name: /Retirer/ })).not.toBeInTheDocument();

    await userEvent.click(within(doc).getByRole("radio", { name: "Trame de l'étudiant" }));
    expect(within(doc).queryByText("1 AC sur 2 couverts par une preuve.")).not.toBeInTheDocument();
  });

  it("test_echeance_passee_et_aucune_demande", async () => {
    mockApi(student, {
      final: final({
        is_open: false,
        can_edit: false,
        deadline: past,
        events: [{ kind: "unlocked", author: { uuid: "t1", first_name: "Hélène", last_name: "Mercier" }, at: "2026-11-20T10:00:00Z", until: past, comment: "Arrêt maladie" }],
      }),
    });
    renderAt("/pae-final");
    expect(await screen.findByText(/Demandez à votre référent PAÉ de débloquer/)).toBeInTheDocument();
    expect(screen.getByText(/, par Hélène Mercier : Arrêt maladie$/)).toBeInTheDocument();
    expect(screen.getAllByText("Synthèse pas encore rédigée.")).toHaveLength(2);
    vi.restoreAllMocks();

    mockApi(student);
    renderAt("/pae-final");
    expect(await screen.findByText("Aucun PAÉ final ne vous est demandé pour l'instant.")).toBeInTheDocument();
  });

  it("test_le_referent_suit_et_debloque", async () => {
    const user = userEvent.setup();
    const calls = mockApi(referent, { final: final({ state: "submitted", submitted_at: past, can_edit: false, can_unlock: true }) });
    renderAt("/pae-final");
    const card = await screen.findByRole("article", { name: "PAÉ final, GEII S3 2026-2027" });
    expect(within(card).getByText(`Échéance le ${formatDeadline(past)}. Compétences demandées : 2. C2, 4. C4. Au choix de l'étudiant.`)).toBeInTheDocument();
    expect(await within(card).findByText("1 remis sur 2, 1 en retard.")).toBeInTheDocument();
    expect(within(card).getByText("en retard").closest("tr")).toHaveTextContent("Hugo Petit");
    expect(within(card).getByRole("link", { name: "Chloé Martin" })).toHaveAttribute("href", "/pae-final/f1");
    expect(screen.queryByRole("form", { name: "Demander un PAÉ final" })).not.toBeInTheDocument();

    await user.click(within(card).getByRole("button", { name: "Débloquer Hugo Petit" }));
    const form = within(card).getByRole("form", { name: "Débloquer le PAÉ final de Hugo Petit" });
    const submit = within(form).getByRole("button", { name: "Débloquer" });
    expect(submit).toBeDisabled();
    await user.type(within(form).getByLabelText("Nouvelle échéance"), "2027-01-20");
    await user.type(within(form).getByLabelText("Motif (facultatif)"), "Stage à l'étranger");
    await user.click(submit);
    expect(posted(calls, "/api/v1/final-requests/r1/unlock/")).toEqual({
      student: "s2",
      until: new Date("2027-01-20T23:59:00").toISOString(),
      comment: "Stage à l'étranger",
    });

    // Le document d'un étudiant, lu par l'équipe, se débloque aussi depuis sa page.
    await user.click(within(card).getByRole("link", { name: "Chloé Martin" }));
    const doc = await screen.findByRole("article", { name: "PAÉ final de Chloé Martin" });
    await user.click(within(doc).getByRole("button", { name: "Débloquer ce PAÉ final" }));
    await user.click(within(doc).getByRole("button", { name: "Annuler" }));
    await user.click(within(doc).getByRole("button", { name: "Débloquer ce PAÉ final" }));
    await user.type(within(doc).getByLabelText("Nouvelle échéance"), "2027-01-20");
    await user.click(within(doc).getByRole("button", { name: "Débloquer" }));
    expect(posted(calls, "/api/v1/finals/f1/unlock/")).toMatchObject({ comment: "" });
  });

  it("test_le_directeur_modifie_une_demande_commencee", async () => {
    const user = userEvent.setup();
    const calls = mockApi(director, { requests: [{ ...request, can_edit: true, instructions: "Une page par compétence." }] });
    renderAt("/pae-final");
    await user.click(await screen.findByRole("button", { name: "Modifier la demande PAÉ final" }));
    const form = screen.getByRole("form", { name: "Modifier la demande PAÉ final" });
    expect(within(form).getByLabelText("Consignes (facultatives)")).toHaveValue("Une page par compétence.");
    expect(within(form).getByText(/les compétences demandées ne changent plus/)).toBeInTheDocument();
    expect(within(form).queryByRole("checkbox")).not.toBeInTheDocument();
    await user.clear(within(form).getByLabelText("Titre"));
    await user.type(within(form).getByLabelText("Titre"), "PAÉ final BUT2");
    await user.selectOptions(within(form).getByLabelText("Trame du document"), "guided");
    expect(within(form).getByRole("note")).toHaveTextContent("Les PAÉ finaux en cours prendront cette trame");
    await user.click(within(form).getByRole("button", { name: "Enregistrer la demande" }));
    expect(patched(calls, "/api/v1/final-requests/r1/")).toEqual({
      title: "PAÉ final BUT2",
      instructions: "Une page par compétence.",
      templates: "guided",
    });
    expect(await screen.findByRole("button", { name: "Modifier la demande PAÉ final" })).toBeInTheDocument();
  });

  it("test_le_directeur_modifie_une_demande_pas_encore_ouverte", async () => {
    const user = userEvent.setup();
    const calls = mockApi(director, { requests: [{ ...request, can_edit: true, started: false }] });
    renderAt("/pae-final");
    await user.click(await screen.findByRole("button", { name: "Modifier la demande PAÉ final" }));
    const form = screen.getByRole("form", { name: "Modifier la demande PAÉ final" });
    expect(await within(form).findByRole("group", { name: "Compétences demandées (2/4)" })).toBeInTheDocument();
    await user.click(within(form).getByRole("checkbox", { name: "1. C1" }));
    await user.clear(within(form).getByLabelText("Échéance (23 h 59)"));
    await user.type(within(form).getByLabelText("Échéance (23 h 59)"), "2027-06-05");
    await user.click(within(form).getByRole("button", { name: "Enregistrer la demande" }));
    expect(patched(calls, "/api/v1/final-requests/r1/")).toEqual({
      title: "PAÉ final",
      instructions: "",
      templates: "choice",
      due_at: new Date("2027-06-05T23:59:00").toISOString(),
      competences: ["c2", "c4", "c1"],
    });
  });

  it("test_le_directeur_constitue_un_jury", async () => {
    const user = userEvent.setup();
    const calls = mockApi(director, { requests: [{ ...request, can_edit: true }], juries: [juryA] });
    renderAt("/pae-final");
    const juries = await screen.findByRole("region", { name: "Jurys, PAÉ final" });
    expect(await screen.findByRole("cell", { name: "Jury A" })).toBeInTheDocument(); // colonne « Jury » de la liste
    const card = await within(juries).findByRole("region", { name: /Jury A/ });
    expect(within(card).getByRole("heading", { name: "PAÉ finaux affectés (1)" })).toBeInTheDocument();

    await user.selectOptions(within(card).getByLabelText("Ajouter un membre"), "t2");
    await user.click(within(card).getByRole("button", { name: "Ajouter" }));
    expect(calls.find((c) => c.url === "/api/v1/juries/j1/members/")?.data).toEqual({ members: ["t2"] });

    // Hugo n'a pas de jury : on l'affecte.
    await user.click(within(card).getByRole("checkbox", { name: "Hugo Petit" }));
    await user.click(within(card).getByRole("button", { name: "Affecter au jury" }));
    expect(posted(calls, "/api/v1/juries/j1/assign/")).toEqual({ students: ["s2"] });
    await user.click(within(card).getByRole("button", { name: "Retirer Chloé Martin du jury Jury A" }));
    expect(posted(calls, "/api/v1/juries/j1/unassign/")).toEqual({ final: "f1" });

    const form = within(juries).getByRole("form", { name: "Nouveau jury pour PAÉ final" });
    await user.type(within(form).getByLabelText("Nom du jury"), "Jury B");
    await user.click(within(form).getByRole("button", { name: "Créer le jury" }));
    expect(posted(calls, "/api/v1/juries/")).toEqual({ request: "r1", name: "Jury B", deadline: null });
  });

  it("test_un_membre_voit_sa_file_du_jury", async () => {
    const member = { ...referent, uuid: "t2", roles: [{ role: "jury_member", department: "GEII", scope_type: "jury", scope_id: "j1" }] } as Me;
    const pending = { uuid: "f2", student: { uuid: "s2", first_name: "Hugo", last_name: "Petit" }, state: "draft" as const, submitted_at: null, readable: false, parts: 2, assessed: 0 };
    mockApi(member, { requests: [], juries: [{ ...juryA, can_edit: false, candidates: [], members: [colleague], finals: [...juryA.finals, pending] }] });
    renderAt("/pae-final");
    const queue = await screen.findByRole("region", { name: "Mes jurys" });
    expect(within(queue).getByRole("link", { name: "Chloé Martin" })).toHaveAttribute("href", "/pae-final/f1");
    expect(within(queue).queryByRole("link", { name: "Hugo Petit" })).not.toBeInTheDocument();
    expect(within(queue).getByText("pas encore remis")).toBeInTheDocument();
    expect(within(queue).getByText(/1\/2 compétences évaluée$/)).toBeInTheDocument();
  });

  it("test_un_membre_du_jury_evalue_et_publie", async () => {
    const user = userEvent.setup();
    const member = { ...referent, uuid: "t2", roles: [{ role: "jury_member", department: "GEII", scope_type: "jury", scope_id: "j1" }] } as Me;
    const calls = mockApi(member, { final: final({ state: "submitted", submitted_at: past, can_edit: false, can_assess: true, read_from: "snapshot", snapshot_at: past }) });
    renderAt("/pae-final/f1");
    const form = await screen.findByRole("form", { name: "Évaluer : C2" });
    expect(screen.queryByRole("form", { name: "Évaluer : C4" })).toBeInTheDocument(); // une évaluation par compétence
    const result = within(form).getByRole("group", { name: "Résultat" });
    await user.selectOptions(within(result).getByLabelText("Niveau"), "acquired");
    expect(within(result).getByLabelText("Axes d'amélioration, un par ligne (1 attendu(s))")).toBeInTheDocument();
    await user.type(within(result).getByLabelText(/Axes d'amélioration/), "Chiffrer les marges.");
    await user.click(within(form).getByRole("radio", { name: "A (acquis)" }));
    await user.type(within(form).getByLabelText("Texte du jury (appréciation, conseil)"), "Démarche solide.");
    await user.click(within(form).getByRole("button", { name: "Enregistrer le brouillon" }));
    const draft = { part: 1, criteria: [{ criterion: "result", level: "acquired", axes: ["Chiffrer les marges."] }], decision: "A", text: "Démarche solide." };
    expect(posted(calls, "/api/v1/finals/f1/assess/")).toEqual(draft);

    await user.click(within(form).getByRole("button", { name: "Publier" }));
    await user.click(within(form).getByRole("button", { name: "Confirmer la publication" }));
    expect(posted(calls, "/api/v1/finals/f1/publish-assessment/")).toEqual({ part: 1 });
  });

  it("test_le_directeur_regle_la_note_du_jury", async () => {
    const user = userEvent.setup();
    const calls = mockApi(director);
    renderAt("/pae-final");
    const form = await screen.findByRole("form", { name: "Note du jury, GEII" });
    expect(within(form).queryByLabelText("Coefficient")).not.toBeInTheDocument();
    await user.click(within(form).getByRole("checkbox", { name: "Le jury rend une note (semestres pairs)" }));
    await user.clear(within(form).getByLabelText("Coefficient"));
    await user.type(within(form).getByLabelText("Coefficient"), "2");
    await user.type(within(form).getByLabelText("Note minimale (facultative)"), "10");
    await user.click(within(form).getByRole("button", { name: "Enregistrer" }));
    expect(sent(calls, "/api/v1/departments/GEII/jury-grade", "PUT")).toEqual({ enabled: true, scale: 20, coefficient: 2, minimum: 10 });
  });

  it("test_le_jury_note_et_voit_l_avertissement", async () => {
    const user = userEvent.setup();
    const member = { ...referent, uuid: "t2", roles: [{ role: "jury_member", department: "GEII", scope_type: "jury", scope_id: "j1" }] } as Me;
    const rule = { enabled: true, scale: 20, coefficient: 2, minimum: 10 };
    const draft = { decision: "A" as const, grade: 8, warning: "Note et décision incohérentes : décision A avec une note inférieure à 10/20.", text: "", criteria: [], published_at: null, published_by: null, updated_at: past };
    const base = final({ state: "submitted", submitted_at: past, can_edit: false, can_assess: true, grade_rule: rule });
    const calls = mockApi(member, { final: { ...base, parts: [{ ...base.parts[0]!, assessment: draft }, base.parts[1]!] } });
    renderAt("/pae-final/f1");
    const form = await screen.findByRole("form", { name: "Évaluer : C2" });
    expect(within(form).getByRole("note")).toHaveTextContent("décision A avec une note inférieure à 10/20");
    const grade = within(form).getByLabelText("Note sur 20");
    expect(grade).toHaveValue(8);
    await user.clear(grade);
    await user.type(grade, "12.5");
    await user.click(within(form).getByRole("button", { name: "Enregistrer le brouillon" }));
    expect(posted(calls, "/api/v1/finals/f1/assess/")).toMatchObject({ part: 1, decision: "A", grade: 12.5 });
  });

  it("test_l_etudiant_lit_l_evaluation_publiee", async () => {
    const assessment = {
      decision: "NA" as const,
      text: "Reprendre la justification.",
      criteria: [{ criterion: "justification" as const, level: "nacq" as const, axes: ["Citer les sources.", "Comparer deux solutions."] }],
      published_at: past,
      published_by: { uuid: "t2", first_name: "Paul", last_name: "Durand" },
      updated_at: past,
      grade: 8.5,
      warning: "",
    };
    const base = final({ state: "submitted", submitted_at: past, can_edit: false });
    mockApi(student, { final: { ...base, parts: [{ ...base.parts[0]!, assessment }, base.parts[1]!] } });
    renderAt("/pae-final");
    const section = await screen.findByRole("region", { name: "Évaluation du jury, C2" });
    expect(within(section).getByText("NA (non acquis)")).toBeInTheDocument();
    expect(within(section).getByText("Justification : Non acquis")).toBeInTheDocument();
    expect(within(section).getByText("Comparer deux solutions.")).toBeInTheDocument();
    expect(within(section).getByText(/par Paul Durand/)).toBeInTheDocument();
    expect(within(section).getByText("8,5")).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Évaluation du jury, C4" })).not.toBeInTheDocument();
    expect(screen.queryByRole("form", { name: /Évaluer/ })).not.toBeInTheDocument();
  });

  it("test_le_directeur_demande_une_partie_des_competences", async () => {
    const user = userEvent.setup();
    const calls = mockApi(director);
    renderAt("/pae-final");
    const form = await screen.findByRole("form", { name: "Demander un PAÉ final" });
    await user.selectOptions(within(form).getByLabelText("Semestre"), "sem3");
    expect(within(form).getByRole("group", { name: "Compétences demandées (4/4)" })).toBeInTheDocument();
    await user.click(within(form).getByRole("checkbox", { name: "1. C1" }));
    await user.click(within(form).getByRole("checkbox", { name: "3. C3" }));
    expect(within(form).getByRole("group", { name: "Compétences demandées (2/4)" })).toBeInTheDocument();
    await user.click(within(form).getByRole("checkbox", { name: "3. C3" }));
    await user.type(within(form).getByLabelText("Échéance (23 h 59)"), "2027-06-05");
    await user.type(within(form).getByLabelText("Consignes (facultatives)"), "BUT2 : trois compétences sur quatre.");
    await user.selectOptions(within(form).getByLabelText("Trame du document"), "choice");
    await user.click(within(form).getByRole("button", { name: "Demander le PAÉ final" }));
    expect(posted(calls, "/api/v1/final-requests/")).toEqual({
      semester: "sem3",
      competences: ["c2", "c4", "c3"],
      due_at: new Date("2027-06-05T23:59:00").toISOString(),
      title: "PAÉ final",
      instructions: "BUT2 : trois compétences sur quatre.",
      templates: "choice",
    });
  });
});
