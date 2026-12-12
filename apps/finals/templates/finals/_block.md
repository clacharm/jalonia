{% load markdown_export %}{% autoescape off %}{% if b.kind == "heading" %}
#### {{ b.text|md }}
{% elif b.kind == "quote" %}
{{ b.text|md_quote }}
{% elif b.kind == "criterion" %}
**{{ b.criterion }}**  
{{ b.text|md_block }}
{% elif b.kind == "proof" %}{% if b.proof %}
**{% if number %}P{{ number }}. {% endif %}{{ b.proof.title|md }}** (preuve {{ b.proof.state }}{% if b.proof.outcomes %} · {% for o in b.proof.outcomes %}{{ o|md }}{% if not forloop.last %}, {% endif %}{% endfor %}{% endif %})
{% for label, text in b.proof.analysis %}{% if text %}
*{{ label }}*  
{{ text|md_block }}
{% endif %}{% endfor %}{% for t in b.proof.traces %}{% include "finals/_trace.md" %}{% endfor %}{% endif %}
{% elif b.kind == "trace" %}{% if b.trace %}{% include "finals/_trace.md" with t=b.trace %}{% if b.caption %}
*{{ b.caption|md }}*
{% endif %}{% else %}
*Trace supprimée depuis.*
{% endif %}{% elif b.kind == "image" %}
Image : {{ b.image.caption|md }}
{% else %}
{{ b.text|md_block }}
{% endif %}{% endautoescape %}
