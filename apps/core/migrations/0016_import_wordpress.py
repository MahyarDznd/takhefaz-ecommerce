from django.db import migrations


def import_wordpress(apps, schema_editor):
    """Copy the old WordPress/WooCommerce rows when wp_posts exists.

    On a fresh SQLite database (or any database without the old tables) this is
    a no-op, so the seeded demo content stays untouched.
    """
    from apps.core import wordpress

    if not wordpress.wordpress_available():
        return
    wordpress.sync_from_wordpress(reset=True)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0015_product_categories"),
    ]

    operations = [
        migrations.RunPython(import_wordpress, migrations.RunPython.noop),
    ]
