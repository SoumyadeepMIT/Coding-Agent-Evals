"""Turn titles into URL slugs."""
import re


def slugify(title, max_length=40):
    slug = title.lower()
    slug = re.sub(r"[^a-z0-9]", "-", slug)
    return slug[:max_length]
