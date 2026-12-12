{% load markdown_export %}{% autoescape off %}{% if part.assessment %}{% with a=part.assessment %}
### Évaluation du jury
{% if a.decision %}
**Décision :** {{ a.decision }}
{% endif %}{% if a.grade %}
**Note :** {{ a.grade }}
{% endif %}
{% for c in a.criteria %}- **{{ c.label }} :** {{ c.level }}{% for axis in c.axes %}
  - {{ axis|md }}{% endfor %}
{% endfor %}
{{ a.text|md_block }}

*Publiée le {{ a.published_on }}{% if a.published_by %} par {{ a.published_by|md }}{% endif %}.*
{% endwith %}{% endif %}{% endautoescape %}
