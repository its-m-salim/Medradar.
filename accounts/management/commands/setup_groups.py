from django.core.management.base import BaseCommand

from accounts.role_permissions import ROLE_PERMISSIONS, configure_role_group


class Command(BaseCommand):
    help = "Создаёт группы MedRadar и назначает им права"

    def handle(self, *args, **options):
        for role in ROLE_PERMISSIONS:
            configure_role_group(role)
            self.stdout.write(f"Права группы {role} настроены")
