import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useId, useState } from "react";

import {
  getV1EnrollmentsListQueryKey,
  getV1SemestersListQueryKey,
  v1DepartmentsStudentImportsCreate,
} from "../../lib/api/generated/endpoints/v1/v1";
import type { ImportReport } from "../../lib/api/generated/model";
import { currentAcademicYear } from "../../lib/academicYear";
import { errorPayload, httpStatus } from "../../lib/http";

function errorMessage(error: unknown): string {
  if (httpStatus(error) === 403) return "L'import des étudiants est réservé au directeur des études.";
  const data = errorPayload<{ detail?: string; academic_year?: string[] }>(error);
  if (data?.detail) return data.detail;
  if (data?.academic_year) return `Année universitaire : ${data.academic_year.join(" ")}`;
  return "L'import a échoué. Réessayez plus tard.";
}

function ReportSummary({ report }: { report: ImportReport }) {
  if (report.rejected.length > 0) {
    return (
      <div role="alert" className="space-y-2 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">
        <p className="font-semibold">
          {report.rejected.length} ligne(s) rejetée(s) : rien n'a été importé. Corrigez le fichier, puis vérifiez-le à nouveau.
        </p>
        <table className="w-full text-left">
          <caption className="sr-only">Lignes rejetées</caption>
          <thead>
            <tr>
              <th scope="col" className="pr-4">Ligne</th>
              <th scope="col">Motifs</th>
            </tr>
          </thead>
          <tbody>
            {report.rejected.map((r) => (
              <tr key={r.line}>
                <td className="pr-4 align-top">{r.line}</td>
                <td>{r.reasons.join(" ; ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }
  return (
    <div role="status" className="rounded border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-900">
      <p className="font-semibold">
        {report.applied ? "Import terminé." : "Fichier vérifié : aucune erreur. Rien n'est encore enregistré."}
      </p>
      <ul className="list-inside list-disc">
        <li>{report.rows} ligne(s) lue(s)</li>
        <li>
          Étudiants : {report.students_created} nouveau(x), {report.students_updated} mis à jour
        </li>
        <li>
          Inscriptions : {report.enrollments_created} nouvelle(s), {report.enrollments_updated} modifiée(s),{" "}
          {report.enrollments_unchanged} inchangée(s), {report.enrollments_archived} archivée(s)
        </li>
        <li>
          Semestres créés : {report.semesters_created} ; groupes créés : {report.groups_created}
        </li>
      </ul>
    </div>
  );
}

/** Dépôt du fichier des étudiants (Excel ou CSV) : vérification (simulation), puis import. */
export function StudentImportCard({ department }: { department: string }) {
  const ids = { file: useId(), year: useId(), archive: useId() };
  const queryClient = useQueryClient();
  const [file, setFile] = useState<File | null>(null);
  const [year, setYear] = useState(currentAcademicYear);
  const [archive, setArchive] = useState(false);
  const [report, setReport] = useState<ImportReport | null>(null);

  const mutation = useMutation({
    mutationFn: (dryRun: boolean) =>
      v1DepartmentsStudentImportsCreate(department, {
        file: file as File,
        academic_year: year,
        dry_run: dryRun,
        archive_missing: archive,
      }),
    onSuccess: (data) => {
      setReport(data);
      if (data.applied) {
        void queryClient.invalidateQueries({ queryKey: getV1EnrollmentsListQueryKey() });
        void queryClient.invalidateQueries({ queryKey: getV1SemestersListQueryKey() });
      }
    },
  });

  // Toute modification invalide la vérification précédente.
  function reset() {
    setReport(null);
    mutation.reset();
  }

  const canImport = report !== null && !report.applied && report.rejected.length === 0;

  return (
    <section aria-labelledby="titre-import" className="space-y-3 rounded border border-slate-200 p-4">
      <h2 id="titre-import" className="text-lg font-semibold">
        Importer les étudiants ({department})
      </h2>
      <p className="text-sm text-slate-700">
        Classeur Excel (.xlsx) ou fichier CSV avec les colonnes <code>nip, nom, prenom, email, semestre, groupes, parcours</code>.
        Une seule ligne en erreur et rien n'est importé. Un second import du même fichier ne change rien.
      </p>
      <p className="text-sm">
        <a href={`/api/v1/departments/${department}/student-imports/template`} download className="text-jalonia-700 underline">
          Télécharger le modèle Excel
        </a>{" "}
        <span className="text-slate-600">(colonnes, exemples et liste des parcours)</span>
      </p>
      <div className="flex flex-wrap items-end gap-4">
        <div className="flex flex-col">
          <label htmlFor={ids.file}>Fichier Excel ou CSV</label>
          <input
            id={ids.file}
            type="file"
            accept=".xlsx,.csv,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            onChange={(e) => {
              setFile(e.target.files?.[0] ?? null);
              reset();
            }}
          />
        </div>
        <div className="flex flex-col">
          <label htmlFor={ids.year}>Année universitaire</label>
          <input
            id={ids.year}
            className="rounded border border-slate-300 px-2 py-1"
            value={year}
            pattern="\d{4}-\d{4}"
            onChange={(e) => {
              setYear(e.target.value);
              reset();
            }}
          />
        </div>
        <div className="flex items-center gap-2">
          <input
            id={ids.archive}
            type="checkbox"
            checked={archive}
            onChange={(e) => {
              setArchive(e.target.checked);
              reset();
            }}
          />
          <label htmlFor={ids.archive}>Archiver les inscrits absents du fichier</label>
        </div>
      </div>
      <div className="flex gap-3">
        <button
          type="button"
          className="rounded bg-jalonia-700 px-3 py-1.5 text-white disabled:opacity-50"
          disabled={!file || mutation.isPending}
          onClick={() => mutation.mutate(true)}
        >
          Vérifier le fichier
        </button>
        {canImport && (
          <button
            type="button"
            className="rounded bg-emerald-700 px-3 py-1.5 text-white disabled:opacity-50"
            disabled={mutation.isPending}
            onClick={() => mutation.mutate(false)}
          >
            Importer
          </button>
        )}
      </div>
      {mutation.isPending && <p role="status">Traitement du fichier…</p>}
      {mutation.isError && <p role="alert" className="text-red-800">{errorMessage(mutation.error)}</p>}
      {report && <ReportSummary report={report} />}
    </section>
  );
}
