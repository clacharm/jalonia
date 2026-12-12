{% load markdown_export %}{% autoescape off %}
*Trace : {{ t.title|md }}* ({{ t.situation|md }}{% if t.date %}, {{ t.date }}{% endif %})
{% if t.body %}
{{ t.body|md_block }}
{% endif %}{% if t.url %}
Lien : {{ t.url|md }}
{% endif %}{% if t.files %}
Fichiers : {% for f in t.files %}{{ f|md }}{% if not forloop.last %}, {% endif %}{% endfor %}
{% endif %}{% endautoescape %}
