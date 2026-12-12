{% load markdown_export %}{% autoescape off %}# {{ doc.student|md }}

**{{ doc.title|md }}**
{% if doc.intro %}
{{ doc.intro|md_block }}
{% endif %}{% if doc.competences %}
## Compétences
{% for competence in doc.competences %}
### {{ competence.name|md }}
{% for title in competence.titles %}
- {{ title|md }}{% endfor %}
{% endfor %}{% endif %}{% if doc.soft_skills %}
## Savoir-être
{% for soft_skill in doc.soft_skills %}
### {{ soft_skill.name|md }}
{% for title in soft_skill.titles %}
- {{ title|md }}{% endfor %}
{% endfor %}{% endif %}{% if not doc.competences and not doc.soft_skills %}
Aucun élément pour l'instant.
{% endif %}
*Profil de compétences exporté le {{ doc.exported_on }}.*
{% endautoescape %}
