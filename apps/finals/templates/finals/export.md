{% load markdown_export %}{% autoescape off %}# {{ doc.title|md }}

{{ doc.student|md }} · {{ doc.state }}{% if doc.snapshot_on %} · document tel que remis le {{ doc.snapshot_on }}{% endif %}

{% if doc.view == "jury" %}{{ doc.view_label }}{% else %}{{ doc.template }}{% endif %} · exporté le {{ doc.exported_on }}
{% if doc.instructions %}
## Consignes

{{ doc.instructions|md_block }}
{% endif %}{% for part in doc.parts %}
## {{ part.heading|md }}

*{{ part.name|md }}*
{% if doc.view == "jury" %}
### Apprentissages critiques

{{ part.covered }} AC sur {{ part.outcomes|length }} couverts par une preuve.
{% if part.outcomes %}
| AC | Énoncé | {% if doc.snapshot_on %}État à la remise{% else %}Dernier état publié{% endif %} | Preuves |
|---|---|---|---|
{% for o in part.outcomes %}| {{ o.code|md }} | {{ o.text|md }} | {{ o.current|default:"pas encore évalué" }} | {% if o.proofs %}{{ o.proofs }}{% else %}aucune preuve{% endif %} |
{% endfor %}{% endif %}
### Preuves
{% for number, b in part.proofs %}{% include "finals/_block.md" %}{% empty %}
*Aucune preuve dans le document.*
{% endfor %}
### Synthèse selon les 5 critères
{% for c in part.criteria %}
**{{ c.label }}**  
{% if c.text %}{{ c.text|md_block }}{% else %}*non rédigé*{% endif %}
{% endfor %}{% if part.complements %}
### Compléments
{% for b in part.complements %}{% include "finals/_block.md" with number=None %}{% endfor %}{% endif %}{% elif doc.free %}{% for b in part.blocks %}{% include "finals/_block.md" with number=None %}{% empty %}
*Partie vide.*
{% endfor %}{% else %}
### Apprentissages critiques

{% for o in part.outcomes %}- **{{ o.code|md }}** {{ o.text|md }} ({{ o.current|default:"pas encore évalué" }})
{% endfor %}
### Preuves
{% for number, b in part.proofs %}{% include "finals/_block.md" with number=None %}{% empty %}
*Aucune preuve insérée.*
{% endfor %}
### Synthèse selon les 5 critères
{% if part.answered %}{% for c in part.criteria %}{% if c.text %}
**{{ c.label }}**  
{{ c.text|md_block }}
{% endif %}{% endfor %}{% else %}
*Synthèse pas encore rédigée.*
{% endif %}{% if part.complements %}
### Compléments
{% for b in part.complements %}{% include "finals/_block.md" with number=None %}{% endfor %}{% endif %}{% endif %}{% include "finals/_assessment.md" %}{% endfor %}{% endautoescape %}
