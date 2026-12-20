from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from apps.integrations.models import Connector, SyncRun
from apps.integrations.scodoc.sync import SyncAlreadyRunning, sync_connector


class Command(BaseCommand):
    help = "Synchronise les étudiants d'un département depuis ScoDoc 9 (idempotent ; à planifier chaque nuit)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--departement", required=True, help="Code du département dans Jalonia (ex. GEII).")
        parser.add_argument("--simulation", action="store_true", help="Lit ScoDoc et compte sans rien écrire.")

    def handle(self, *args: Any, **options: Any) -> None:
        connector = Connector.objects.filter(
            department__code=options["departement"], kind=Connector.Kind.SCODOC, enabled=True
        ).first()
        if connector is None:
            raise CommandError(f"Aucun connecteur ScoDoc actif pour {options['departement']}.")
        try:
            run = sync_connector(connector, dry_run=options["simulation"])
        except SyncAlreadyRunning as exc:
            raise CommandError(str(exc)) from exc
        if run.status != SyncRun.Status.SUCCESS:
            raise CommandError(f"Échec : {run.report.get('error')}")
        report = run.report
        prefix = "Simulation (rien n'est écrit) : " if run.dry_run else ""
        self.stdout.write(
            f"{prefix}{len(report['formsemestres'])} formsemestre(s), {report['rows']} étudiant(s). "
            f"Étudiants : {report['students_created']} créé(s), {report['students_updated']} mis à jour. "
            f"Inscriptions : {report['enrollments_created']} créée(s), {report['enrollments_updated']} mise(s) à jour, "
            f"{report['enrollments_unchanged']} inchangée(s), {report['enrollments_archived']} archivée(s). "
            f"Écartés : {len(report['skipped'])}."
        )
        for warning in report["warnings"]:
            self.stdout.write(f"Attention : {warning}")
        for item in report["skipped"]:
            self.stdout.write(f"Écarté : {item['student']} ({' ; '.join(item['reasons'])})")
