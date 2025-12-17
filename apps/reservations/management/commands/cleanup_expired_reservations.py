"""
Management command to cleanup expired reservations.

Usage:
    python manage.py cleanup_expired_reservations

For production, set up a cron job to run this command periodically:
    
    # Run every minute
    * * * * * cd /path/to/project && python manage.py cleanup_expired_reservations >> /var/log/reservation_cleanup.log 2>&1
    
    # Or every 5 minutes
    */5 * * * * cd /path/to/project && python manage.py cleanup_expired_reservations >> /var/log/reservation_cleanup.log 2>&1
"""
from django.core.management.base import BaseCommand
from apps.reservations.services import ReservationService


class Command(BaseCommand):
    help = 'Cleanup expired reservations and release their stock'
    
    def handle(self, *args, **options):
        self.stdout.write('Starting reservation cleanup...')
        
        count = ReservationService.cleanup_expired_reservations()
        
        if count > 0:
            self.stdout.write(
                self.style.SUCCESS(f'Successfully cleaned up {count} expired reservations')
            )
        else:
            self.stdout.write('No expired reservations found')
