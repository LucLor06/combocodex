from django.core.management.base import BaseCommand
from main.models import Patch

class Command(BaseCommand):
    help = 'Apply all patches to existing combos'

    def handle(self, *args, **options):
        patch_count = Patch.objects.count()
        self.stdout.write(f'Applying {patch_count} patches...')

        updated_combos = Patch.objects.apply()
        self.stdout.write(self.style.SUCCESS(f'Applied {patch_count} patches accross {updated_combos} combos'))