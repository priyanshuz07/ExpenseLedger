from django.contrib.staticfiles.management.commands.runserver import Command as StaticRunserver
from django.core.management import CommandError


class Command(StaticRunserver):
    """Use the dedicated loopback address for this demonstration."""

    default_port = "8001"

    def handle(self, *args, **options):
        addresses = (None, "", self.default_port, f"127.0.0.1:{self.default_port}")
        if options["addrport"] not in addresses or options["use_ipv6"]:
            raise CommandError("Run ExpenseLedger at http://127.0.0.1:8001/.")
        return super().handle(*args, **options)
