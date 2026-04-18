#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'incident_system.settings')
django.setup()

from django.conf import settings
from django.contrib.auth.models import User
from incidents.models import Incident
from incidents.email import send_incident_created_email

print("=" * 70)
print("FULL EMAIL TEST - CREATE INCIDENT & SEND EMAIL")
print("=" * 70)

# Get or create a test user
user, created = User.objects.get_or_create(
    username='testuser',
    defaults={'email': 'ramirezwemji@gmail.com', 'is_staff': True}
)
print(f"\n✓ Test user: {user.username} ({user.email})")

# Create test incident
incident = Incident.objects.create(
    title='TEST INCIDENT - Email System',
    description='This is a test incident to verify the email system is working properly with all incident details.',
    category='IT',
    priority=1,  # High
    status='open',
    reported_by=user
)
print(f"✓ Test incident created: #{incident.id} - {incident.title}")

# Send email
print("\n" + "=" * 70)
print("SENDING EMAIL...")
print("=" * 70)

try:
    result = send_incident_created_email(incident)
    print(f"\n✓ Email sent successfully! Result: {result}")
    print(f"\nCheck your email at: {settings.SAO_OFFICE_EMAIL}")
    print("The email should include:")
    print(f"  - Incident #{incident.id}: {incident.title}")
    print(f"  - Description: {incident.description}")
    print(f"  - Category: {incident.category}")
    print(f"  - Priority: {incident.get_priority_display()}")
    print(f"  - Reporter: {user.username}")
except Exception as e:
    print(f"\n✗ ERROR sending email:")
    print(f"  {type(e).__name__}: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
