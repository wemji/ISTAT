"""
Email utility functions for sending incident notifications
"""
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def _get_sao_office_recipients():
    """Return the SAO office email address as recipient list."""
    if getattr(settings, 'SAO_OFFICE_EMAIL', None):
        return [settings.SAO_OFFICE_EMAIL]
    return []


def send_incident_notification(incident, action, user, context=None):
    """
    Send email notifications for incident actions
    
    Args:
        incident: The Incident object
        action: Type of action ('assigned', 'status_changed', 'commented')
        user: User performing the action
        context: Additional context data for the email
    """
    try:
        # Determine recipient and email template based on action
        recipients = []
        template_name = None
        subject = None
        
        if action == 'assigned':
            # Send to assigned staff member
            if incident.assigned_to and incident.assigned_to.email:
                recipients = [incident.assigned_to.email]
                template_name = 'incident_assigned'
                subject = f"[Incident #{incident.id}] Assigned: {incident.title}"
                context = {
                    'incident': incident,
                    'assigned_by': user,
                    'recipient_name': incident.assigned_to.get_full_name() or incident.assigned_to.username,
                }
        
        elif action == 'status_changed':
            # Send to reporter and assigned staff
            recipients = []
            if incident.reported_by and incident.reported_by.email:
                recipients.append(incident.reported_by.email)
            if incident.assigned_to and incident.assigned_to.email:
                recipients.append(incident.assigned_to.email)
            
            template_name = 'incident_status_changed'
            subject = f"[Incident #{incident.id}] Status Updated: {incident.get_status_display()}"
            context = {
                'incident': incident,
                'updated_by': user,
                'old_status': context.get('old_status') if context else None,
                'new_status': incident.get_status_display(),
            }
        
        elif action == 'commented':
            # Send to reporter and assigned staff (excluding commenter)
            recipients = []
            if incident.reported_by and incident.reported_by.email and incident.reported_by != user:
                recipients.append(incident.reported_by.email)
            if incident.assigned_to and incident.assigned_to.email and incident.assigned_to != user:
                recipients.append(incident.assigned_to.email)
            
            template_name = 'incident_commented'
            subject = f"[Incident #{incident.id}] New Comment: {incident.title}"
            context = {
                'incident': incident,
                'commenter': user,
                'comment_text': context.get('comment_text') if context else 'A new comment was added',
            }
        
        elif action == 'incident_created':
            # Send to staff about new incident
            from django.contrib.auth.models import User as DjangoUser
            staff_users = DjangoUser.objects.filter(is_staff=True)
            recipients = [staff.email for staff in staff_users if staff.email]
            
            template_name = 'incident_created'
            subject = f"[New Incident #{incident.id}] {incident.title}"
            context = {
                'incident': incident,
                'priority_level': incident.get_priority_display(),
            }
        
        # Override recipient list to SAO office only if configured.
        sao_recipients = _get_sao_office_recipients()
        if sao_recipients:
            recipients = sao_recipients

        if not recipients or not template_name:
            return False
        
        # Render email template
        html_message = render_to_string(
            f'emails/{template_name}.html',
            context
        )
        plain_message = render_to_string(
            f'emails/{template_name}.txt',
            context
        )
        
        # Send email
        email = EmailMultiAlternatives(
            subject=subject,
            body=plain_message,
            from_email=settings.EMAIL_HOST_USER,
            to=recipients
        )
        email.attach_alternative(html_message, 'text/html')
        email.send(fail_silently=False)
        
        logger.info(f"Email sent to {recipients} for incident {incident.id} - {action}")
        return True
    
    except Exception as e:
        logger.error(f"Failed to send email notification: {str(e)}")
        return False


def send_otp_email(user, code, purpose='login'):
    """Send a one-time OTP code to the user's email."""
    try:
        subject = f"Saint Bridget School OTP Verification"
        context = {
            'user': user,
            'code': code,
            'purpose': purpose,
        }
        html_message = render_to_string('emails/otp_code.html', context)
        plain_message = render_to_string('emails/otp_code.txt', context)

        email = EmailMultiAlternatives(
            subject=subject,
            body=plain_message,
            from_email=settings.EMAIL_HOST_USER,
            to=[user.email]
        )
        email.attach_alternative(html_message, 'text/html')
        email.send(fail_silently=False)

        logger.info(f"OTP email sent to {user.email} for {purpose}")
        return True
    except Exception as e:
        logger.error(f"Failed to send OTP email: {str(e)}")
        return False


def send_assignment_email(incident, assigned_to_user):
    """Send notification when incident is assigned"""
    return send_incident_notification(incident, 'assigned', assigned_to_user)


def send_status_update_email(incident, updated_by_user, old_status):
    """Send notification when incident status changes"""
    return send_incident_notification(
        incident, 'status_changed', updated_by_user,
        context={'old_status': old_status}
    )


def send_comment_email(incident, commenter, comment_text):
    """Send notification when comment is added"""
    return send_incident_notification(
        incident, 'commented', commenter,
        context={'comment_text': comment_text}
    )


def send_incident_created_email(incident):
    """Send notification to staff when new incident is created"""
    return send_incident_notification(incident, 'incident_created', incident.reported_by)
