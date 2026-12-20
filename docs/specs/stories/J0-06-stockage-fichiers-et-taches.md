# Story J0-06 : Stockage des fichiers par empreinte et tâches de fond

**Estimation** : M
**Dépendances** : J0-05

## Contexte architectural

Les traces des étudiants (photos, documents) sont stockées **une seule fois,
sous leur empreinte SHA-256**. Une même photo partagée entre les membres
d'une équipe, ou réutilisée dans plusieurs preuves, n'occupe qu'une place, et
les instantanés des PAÉ finaux restent immuables. Les images sont
normalisées : HEIC converti en JPEG, **métadonnées EXIF supprimées (dont la
position GPS)**. Les fichiers ne sont jamais servis directement : une vue
vérifie les droits, puis Nginx envoie le fichier (`X-Accel-Redirect`). Cette
story installe aussi les tâches de fond (django-tasks avec stockage en base
PostgreSQL), utilisées ici pour les vignettes.

- **Module concerné** : `apps/traces` (seulement `StoredFile` et
  `Thumbnail` à ce stade), `apps/core/tasks`
- **Patterns à suivre** : `ScopedViewSet` et registre de périmètres (J0-05)
- **Points d'intégration** : traces (J2), instantanés (J4), Nginx (J5)

## Fichiers concernés

| Fichier | Action | Description |
|---|---|---|
| `apps/traces/models.py` | CRÉER | `StoredFile`, `Thumbnail` |
| `apps/traces/services/storage.py` | CRÉER | `store_upload(upload) -> StoredFile` |
| `apps/traces/services/images.py` | CRÉER | Normalisation : type réel, HEIC → JPEG, EXIF supprimés, taille maximale |
| `apps/traces/tasks.py` | CRÉER | `make_thumbnails(sha256)` |
| `apps/traces/api.py`, `urls.py` | CRÉER | `GET /api/v1/files/{sha}` et `GET /api/v1/files/{sha}/thumb/{size}` |
| `apps/traces/access.py` | CRÉER | `can_read_file(user, stored_file) -> bool`, qui interroge les « référents de fichiers » enregistrés |
| `config/settings/base.py` | MODIFIER | `STORAGES`, `JALONIA_MAX_UPLOAD_MB`, `TASKS` (django-tasks, backend base de données), `PROTECTED_MEDIA_URL` |
| `docker/compose.dev.yml` | MODIFIER | Service `worker` (`manage.py db_worker`) |
| `tests/traces/test_storage.py`, `test_images.py`, `test_file_access.py` | CRÉER | |
| `tests/fixtures/images/` | CRÉER | Petites images de test **générées** (JPEG avec EXIF GPS factice, HEIC, PNG) |

## Implémentation

### Étape 1 : modèles

```python
class StoredFile(models.Model):
    sha256 = models.CharField(primary_key=True, max_length=64)
    size = models.PositiveBigIntegerField()
    mime = models.CharField(max_length=100)
    original_name = models.CharField(max_length=255)
    storage_key = models.CharField(max_length=255, unique=True)  # ab/cd/abcdef….jpg
    width = models.PositiveIntegerField(null=True)
    height = models.PositiveIntegerField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Thumbnail(models.Model):
    stored_file = models.ForeignKey(StoredFile, on_delete=models.CASCADE, related_name="thumbnails")
    size = models.PositiveSmallIntegerField()  # 320, 1024
    storage_key = models.CharField(max_length=255, unique=True)
```

### Étape 2 : `store_upload`

1. Lire le fichier par blocs ; refuser au-delà de `JALONIA_MAX_UPLOAD_MB`.
2. Détecter le **type réel** (signature du fichier, pas l'extension). Types
   autorisés : JPEG, PNG, WebP, HEIC/HEIF, PDF, texte ; les autres sont
   refusés.
3. Images : ouvrir avec Pillow (+ `pillow-heif`), appliquer l'orientation
   EXIF, **réenregistrer sans aucune métadonnée**, convertir HEIC en JPEG,
   réduire à 2 560 px au plus, se protéger des « bombes de
   décompression » (`Image.MAX_IMAGE_PIXELS`).
4. Calculer le SHA-256 **après** normalisation. Si le fichier existe déjà,
   le réutiliser ; sinon, l'écrire sous `ab/cd/<sha>.<ext>`.
5. Mettre en file `make_thumbnails(sha)`.

### Étape 3 : accès aux fichiers

- `can_read_file` interroge des « référents de fichiers » enregistrés par
  les applications : en J2, `Trace` ; en J4, `SnapshotFile`. En J0, aucun
  référent n'existe, donc **tout fichier est refusé**, sauf pour son
  auteur juste après l'envoi (fenêtre de 10 min, utile aux tests et à la
  capture).
- La vue renvoie `X-Accel-Redirect: /protected/<storage_key>` en
  production, et sert le fichier directement en développement
  (`DEBUG`).
- En-têtes : `Content-Disposition` (`inline` pour les images, `attachment`
  pour le reste), `X-Content-Type-Options: nosniff`, cache privé.

### Étape 4 : tâches de fond

- `django-tasks`, backend base de données. Le worker se lance avec `uv run
  python manage.py db_worker`.
- `make_thumbnails` est idempotente : si la vignette existe, elle ne fait
  rien.

## Tests requis

### Tests unitaires

| Test | Description |
|---|---|
| `test_stockage_deduplique` | Le même fichier envoyé deux fois donne un seul `StoredFile` |
| `test_exif_gps_supprime` | Un JPEG avec un GPS factice ressort sans aucune métadonnée EXIF |
| `test_heic_converti_en_jpeg` | Un HEIC devient un JPEG |
| `test_type_reel_controle` | Un exécutable renommé en `.jpg` est refusé |
| `test_taille_maximale` | Un fichier au-delà de la limite est refusé |
| `test_bombe_decompression_refusee` | Une image aux dimensions démesurées est refusée |
| `test_vignettes_idempotentes` | Lancer `make_thumbnails` deux fois ne crée pas de doublon |

### Tests de sécurité

| Test | Description |
|---|---|
| `test_fichier_inaccessible_sans_referent` | Un autre utilisateur reçoit 404 |
| `test_fichier_anonyme_refuse` | Sans session : 401 (décision du 2026-12-10) |
| `test_entete_nosniff` | `X-Content-Type-Options: nosniff` est présent |

## Critères Done

- [ ] Aucune métadonnée EXIF dans les fichiers stockés (test)
- [ ] Les fichiers ne sont jamais accessibles par une URL statique
- [ ] Le worker tourne dans `docker/compose.dev.yml`
- [ ] Images de test générées par un script (`tests/fixtures/make_images.py`),
      sans photo réelle
- [ ] `pillow-heif` (libheif en LGPL) est documenté dans `docs/licences.md`

## Écarts constatés à la réalisation (2026-12-10)

- Le nom d'origine est rangé sur chaque envoi (`FileUpload`) et non sur
  `StoredFile`, car un même contenu peut être envoyé par plusieurs personnes.
  Le téléchargement utilise un nom neutre (`fichier-<empreinte>.<ext>`).
- Tâches de fond : framework `django.tasks` de Django 6 et backend
  `django-tasks-db` (le backport `django-tasks` n'a plus de backend base de
  données). Le worker se lance avec `uv run python manage.py db_worker`. Il
  n'est pas dans `docker/compose.dev.yml` faute d'image Docker de
  l'application (elle viendra avec le déploiement, J5).
- Images de test générées à la volée par `tests/fixtures/make_images.py`,
  sans fichier binaire dans le dépôt.

## Notes

- Le ménage des fichiers non référencés arrive en J5, avec un délai de
  30 jours.
- Plus tard, en J2, la compression côté navigateur réduira la charge
  serveur, mais le serveur **normalise toujours** : on ne fait jamais
  confiance au client.
