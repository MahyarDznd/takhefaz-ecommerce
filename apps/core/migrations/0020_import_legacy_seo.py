from django.db import migrations


def import_legacy_seo(apps, schema_editor):
    """Fill SEO fields and fixed pages from the bundled old-site export."""
    from apps.core.legacy_seo import import_legacy_seo as run_import

    run_import()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0019_seo_fields_and_legacy_tables"),
    ]

    operations = [
        migrations.RunPython(import_legacy_seo, migrations.RunPython.noop),
    ]
