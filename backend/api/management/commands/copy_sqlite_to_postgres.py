from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import serializers
from django.core.management import BaseCommand, CommandError, call_command
from django.core.management.color import no_style
from django.db import connections, transaction

from api.models import Customer, Order, OrderItem, Product


class Command(BaseCommand):
    help = "Copy a read-only SQLite BizPulse snapshot to an empty PostgreSQL database."

    def handle(self, *args, **options):
        if connections["default"].vendor != "postgresql" or "sqlite_source" not in connections:
            raise CommandError("Enable PostgreSQL and configure BIZPULSE_SQLITE_SOURCE first; SQLite remains unchanged.")
        models = [Group, get_user_model(), Product, Customer, Order, OrderItem]
        if any(model.objects.using("default").exists() for model in models):
            raise CommandError("Target database already contains users or business data. Refusing to overwrite.")
        with transaction.atomic(using="sqlite_source"):
            counts = {model: model.objects.using("sqlite_source").count() for model in models}
            fixture = StringIO()
            # Keep the fixture (including Django password hashes) in memory only.
            call_command(
                "dumpdata", "auth.group", "auth.user", "api",
                database="sqlite_source", use_natural_foreign_keys=True,
                stdout=fixture, verbosity=0,
            )
        with transaction.atomic(using="default"):
            for obj in serializers.deserialize("json", fixture.getvalue(), using="default"):
                obj.save(using="default")
            with connections["default"].cursor() as cursor:
                for sql in connections["default"].ops.sequence_reset_sql(no_style(), models):
                    cursor.execute(sql)
            for model, expected in counts.items():
                actual = model.objects.using("default").count()
                if actual != expected:
                    raise CommandError(f"Row verification failed for {model._meta.label}: {actual} != {expected}")
        self.stdout.write(self.style.SUCCESS("Migration successful. Every model count matches the SQLite snapshot."))
        for model, count in counts.items():
            self.stdout.write(f"  {model._meta.label}: {count}")

