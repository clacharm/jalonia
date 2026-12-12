{% load markdown_export %}{% autoescape off %}# {{ doc.title|md }}

{{ doc.student|md }}
{% if doc.intro %}
{{ doc.intro|md_block }}
{% endif %}
{% for competence in doc.competences %}
## {{ competence.name|md }}
{% for item in competence.items %}
### {{ item.title|md }}
{% include "presentation/_item.md" %}{% endfor %}{% empty %}{% if not doc.soft_skills %}
Aucun élément pour l'instant.
{% endif %}{% endfor %}{% if doc.soft_skills %}
## Savoir-être
{% for soft_skill in doc.soft_skills %}
### {{ soft_skill.name|md }}
{% if soft_skill.description %}
*{{ soft_skill.description|md }}*
{% endif %}{% for item in soft_skill.items %}
#### {{ item.title|md }}
{% include "presentation/_item.md" %}{% endfor %}{% endfor %}{% endif %}
*Exporté le {{ doc.exported_on }}.*
{% endautoescape %}
