from django.core.management.base import BaseCommand
from django.core.management import call_command

class Command(BaseCommand):
    help = 'Load sample categories and products into the database.'

    def handle(self, *args, **options):
        call_command('loaddata', 'shop/fixtures/sample_data.json')
        self.stdout.write(self.style.SUCCESS('Sample data loaded successfully.'))
