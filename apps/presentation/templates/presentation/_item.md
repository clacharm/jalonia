{% load markdown_export %}{% autoescape off %}{% if item.text %}
{{ item.text|md_block }}
{% endif %}{% for image in item.images %}
*Image : {{ image.caption|default:"sans légende"|md }}*
{% endfor %}{% if item.others %}
*Fichiers joints : {{ item.others|join:", "|md }}*
{% endif %}{% endautoescape %}
