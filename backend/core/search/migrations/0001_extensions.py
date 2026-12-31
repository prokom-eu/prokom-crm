from django.contrib.postgres.operations import TrigramExtension, UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):
    """Mistyped words and words without Polish letters. The owner of the database may add both."""

    dependencies = []

    operations = [TrigramExtension(), UnaccentExtension()]
