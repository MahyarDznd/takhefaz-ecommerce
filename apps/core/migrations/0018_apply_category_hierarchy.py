from django.db import migrations


def apply_tree(apps, schema_editor):
    from apps.core.category_hierarchy import apply_category_hierarchy

    Category = apps.get_model("core", "Category")
    Product = apps.get_model("core", "Product")
    apply_category_hierarchy(Category, Product)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0017_category_hierarchy_tree"),
    ]

    operations = [
        migrations.RunPython(apply_tree, migrations.RunPython.noop),
    ]
