from datetime import timedelta
from django.utils import timezone

def check_escalation():
    from .models import Incident

    incidents = Incident.objects.filter(status='pending')

    for incident in incidents:
        if timezone.now() - incident.created_at > timedelta(hours=2):
            incident.priority = 'critical'
            incident.save()


def classify_priority(description):
    description = description.lower()

    if "fire" in description or "emergency" in description:
        return "critical"
    elif "broken" in description or "not working" in description:
        return "medium"
    else:
        return "low"
    

    