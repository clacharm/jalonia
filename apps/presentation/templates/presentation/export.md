{% load markdown_export %}{% autoescape off %}# {{ doc.title|md }}

{{ doc.student|md }}
{% if doc.intro %}
{{ doc.intro|md_block }}
{% endif %}
{% for competence in doc.competences %}
## {{ competence.name|md }}
{% for item in competence.items %}
### {{ item.title|md }}
{% if item.text %}
{{ item.text|md_block }}
{% endif %}{% for image in item.images %}
*Image : {{ image.caption|default:"sans légende"|md }}*
{% endfor %}{% if item.others %}
*Fichiers joints : {{ item.others|join:", "|md }}*
{% endif %}{% endfor %}{% empty %}
Aucun élément pour l'instant.
{% endfor %}
*Exporté le {{ doc.exported_on }}.*
{% endautoescape %}
