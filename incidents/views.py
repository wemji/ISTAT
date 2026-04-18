import secrets

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from .models import Incident, Comment, IncidentHistory, EmailOTP
from .forms import (
    IncidentForm, EditIncidentForm, IncidentStatusForm, AssignIncidentForm,
    CommentForm, IncidentFilterForm, RegisterForm, OTPForm
)
from .utils import classify_priority
from .email import (
    send_incident_created_email, send_assignment_email,
    send_status_update_email, send_comment_email, send_otp_email
)
from django.contrib.auth.models import User
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.http import HttpResponseForbidden


def log_incident_action(incident, action, user, description="", old_value="", new_value=""):
    """Helper function to log incident changes"""
    IncidentHistory.objects.create(
        incident=incident,
        action=action,
        changed_by=user,
        description=description,
        old_value=old_value,
        new_value=new_value
    )


def _generate_otp_code():
    return f"{secrets.randbelow(10**6):06d}"


def _send_user_otp(user, purpose):
    code = _generate_otp_code()
    EmailOTP.objects.create(user=user, code=code, purpose=purpose)
    return send_otp_email(user, code, purpose)


def _otp_session_data(request, user, purpose):
    request.session['otp_user_id'] = user.id
    request.session['otp_purpose'] = purpose
    request.session.modified = True


@login_required
def create_incident(request):
    if request.method == 'POST':
        form = IncidentForm(request.POST)
        if form.is_valid():
            incident = form.save(commit=False)
            incident.reported_by = request.user
            incident.priority = classify_priority(incident.description)
            incident.save()
            
            # Log the creation
            log_incident_action(incident, 'created', request.user)
            
            # Send notification email to staff
            try:
                send_incident_created_email(incident)
            except Exception as e:
                print(f"Email notification failed: {e}")
            
            messages.success(request, f'Incident "{incident.title}" created successfully!')
            return redirect('incident_detail', id=incident.id)
    else:
        form = IncidentForm()

    return render(request, 'create_incident.html', {'form': form})


@login_required
def incident_detail(request, id):
    """View detailed information about a specific incident"""
    incident = get_object_or_404(Incident, id=id)
    
    # Check permissions - user can view if they reported it, are assigned it, or are staff
    if not (request.user == incident.reported_by or 
            request.user == incident.assigned_to or 
            request.user.is_staff):
        return HttpResponseForbidden('You do not have permission to view this incident.')
    
    comments = incident.comments.all()
    history = incident.history.all()
    comment_form = CommentForm()
    
    if request.method == 'POST' and 'comment' in request.POST:
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.incident = incident
            comment.author = request.user
            comment.save()
            log_incident_action(incident, 'commented', request.user, f"Comment: {comment.text[:50]}")
            
            # Send email notification about new comment
            try:
                send_comment_email(incident, request.user, comment.text)
            except Exception as e:
                print(f"Email notification failed: {e}")
            
            messages.success(request, 'Comment added successfully!')
            return redirect('incident_detail', id=incident.id)
    
    context = {
        'incident': incident,
        'comments': comments,
        'history': history,
        'comment_form': comment_form,
        'days_open': incident.get_days_open(),
        'is_overdue': incident.is_overdue(),
    }
    return render(request, 'incident_detail.html', context)


@login_required
def edit_incident(request, id):
    """Edit incident details (only reporter or staff can edit)"""
    incident = get_object_or_404(Incident, id=id)
    
    # Check permissions
    if not (request.user == incident.reported_by or request.user.is_staff):
        return HttpResponseForbidden('You do not have permission to edit this incident.')
    
    if request.method == 'POST':
        form = EditIncidentForm(request.POST, instance=incident)
        if form.is_valid():
            old_priority = incident.priority
            updated_incident = form.save(commit=False)
            
            # Log priority change
            if old_priority != updated_incident.priority:
                log_incident_action(
                    incident, 'priority_changed', request.user,
                    old_value=old_priority, new_value=updated_incident.priority
                )
            
            updated_incident.save()
            messages.success(request, 'Incident updated successfully!')
            return redirect('incident_detail', id=incident.id)
    else:
        form = EditIncidentForm(instance=incident)
    
    return render(request, 'edit_incident.html', {'form': form, 'incident': incident})


@login_required
def update_incident_status(request, id):
    """Update incident status, assignment, and resolution notes"""
    incident = get_object_or_404(Incident, id=id)
    
    # Check permissions - only staff or assigned user can update status
    if not (request.user.is_staff or request.user == incident.assigned_to):
        return HttpResponseForbidden('You do not have permission to update this incident.')
    
    if request.method == 'POST':
        form = IncidentStatusForm(request.POST, instance=incident)
        if form.is_valid():
            old_status = incident.status
            old_assigned = incident.assigned_to
            
            updated_incident = form.save(commit=False)
            
            # Log status change
            if old_status != updated_incident.status:
                log_incident_action(
                    incident, 'status_changed', request.user,
                    old_value=old_status, new_value=updated_incident.status
                )
                
                # If resolving, set resolved_at timestamp
                if updated_incident.status == 'resolved':
                    updated_incident.resolved_at = timezone.now()
                    log_incident_action(incident, 'resolved', request.user)
                
                # If reopening, clear resolved_at
                if updated_incident.status == 'reopened':
                    updated_incident.resolved_at = None
                    log_incident_action(incident, 'reopened', request.user)
                
                # Send status update email
                try:
                    send_status_update_email(updated_incident, request.user, old_status)
                except Exception as e:
                    print(f"Email notification failed: {e}")
            
            # Log assignment change
            if old_assigned != updated_incident.assigned_to:
                old_assigned_name = old_assigned.username if old_assigned else "Unassigned"
                new_assigned_name = updated_incident.assigned_to.username if updated_incident.assigned_to else "Unassigned"
                log_incident_action(
                    incident, 'assigned', request.user,
                    old_value=old_assigned_name, new_value=new_assigned_name
                )
                
                # Send assignment email if newly assigned
                if updated_incident.assigned_to and updated_incident.assigned_to != old_assigned:
                    try:
                        send_assignment_email(updated_incident, updated_incident.assigned_to)
                    except Exception as e:
                        print(f"Email notification failed: {e}")
            
            updated_incident.save()
            messages.success(request, 'Incident status updated successfully!')
            return redirect('incident_detail', id=incident.id)
    else:
        form = IncidentStatusForm(instance=incident)
    
    return render(request, 'update_incident_status.html', {'form': form, 'incident': incident})


@login_required
def dashboard(request):
    """Dashboard with filtering and search capabilities"""
    incidents = Incident.objects.all()
    
    # Get filter form
    filter_form = IncidentFilterForm(request.GET or None)
    
    # Apply filters
    if request.GET:
        # Priority filter
        priority = request.GET.get('priority')
        if priority:
            incidents = incidents.filter(priority=priority)
        
        # Status filter
        status = request.GET.get('status')
        if status:
            incidents = incidents.filter(status=status)
        
        # Search filter
        search = request.GET.get('search')
        if search:
            incidents = incidents.filter(
                Q(title__icontains=search) | 
                Q(description__icontains=search) |
                Q(category__icontains=search)
            )
        
        # Assigned to me filter
        if request.GET.get('assigned_to_me'):
            incidents = incidents.filter(assigned_to=request.user)
    
    # Role-based filtering - regular users see only their incidents
    if not request.user.is_staff:
        incidents = incidents.filter(
            Q(reported_by=request.user) | 
            Q(assigned_to=request.user)
        )
    
    # Get statistics
    total_incidents = incidents.count()
    pending_count = incidents.filter(status='pending').count()
    in_progress_count = incidents.filter(status='in_progress').count()
    resolved_count = incidents.filter(status='resolved').count()
    critical_count = incidents.filter(priority='critical').count()
    
    context = {
        'incidents': incidents,
        'filter_form': filter_form,
        'total_incidents': total_incidents,
        'pending_count': pending_count,
        'in_progress_count': in_progress_count,
        'resolved_count': resolved_count,
        'critical_count': critical_count,
    }
    return render(request, 'dashboard.html', context)


@login_required
def assign_incident(request, id):
    """Assign incident to a staff member with form selection"""
    incident = get_object_or_404(Incident, id=id)
    
    # Check permissions
    if not request.user.is_staff:
        return HttpResponseForbidden('Only staff members can assign incidents.')
    
    if request.method == 'POST':
        form = AssignIncidentForm(request.POST, instance=incident)
        if form.is_valid():
            old_assigned = incident.assigned_to
            updated_incident = form.save(commit=False)
            updated_incident.status = 'in_progress'
            updated_incident.save()
            
            new_assigned_name = updated_incident.assigned_to.username if updated_incident.assigned_to else "Unassigned"
            old_assigned_name = old_assigned.username if old_assigned else "Unassigned"
            
            log_incident_action(
                incident, 'assigned', request.user,
                old_value=old_assigned_name, new_value=new_assigned_name
            )
            
            # Send assignment email if newly assigned
            if updated_incident.assigned_to:
                try:
                    send_assignment_email(updated_incident, updated_incident.assigned_to)
                except Exception as e:
                    print(f"Email notification failed: {e}")
            
            messages.success(request, f'Incident assigned to {new_assigned_name}!')
            return redirect('incident_detail', id=incident.id)
        else:
            print(f"Form errors: {form.errors}")
    else:
        form = AssignIncidentForm(instance=incident)
    
    return render(request, 'assign_incident.html', {'form': form, 'incident': incident})


def register(request):
    """User registration with OTP verification."""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()

            if _send_user_otp(user, 'register'):
                _otp_session_data(request, user, 'register')
                messages.success(request, 'Account created. A verification code has been sent to your email.')
                return redirect('verify_otp')

            messages.error(request, 'Unable to send OTP email. Please contact SAO office.')
            return redirect('register')
    else:
        form = RegisterForm()

    return render(request, 'register.html', {'form': form})


def login_view(request):
    """Custom login view that sends OTP to a valid user email."""
    error = None
    username = ''

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = User.objects.filter(username=username).first()

        if user is None or not user.check_password(password):
            error = 'Invalid username or password.'
        elif not user.email:
            error = 'This account does not have a valid email address.'
        else:
            if _send_user_otp(user, 'login'):
                _otp_session_data(request, user, 'login')
                messages.info(request, 'A login OTP has been sent to your email address.')
                return redirect('verify_otp')
            error = 'Unable to send login OTP. Please contact SAO office.'

    return render(request, 'registration/login.html', {'error': error, 'username': username})


def verify_otp(request):
    """Verify the user OTP and complete login or registration."""
    user_id = request.session.get('otp_user_id')
    purpose = request.session.get('otp_purpose')

    if not user_id or not purpose:
        messages.error(request, 'OTP session expired. Please login again.')
        return redirect('login')

    user = User.objects.filter(id=user_id).first()
    if not user:
        messages.error(request, 'Unable to verify your OTP. Please try again.')
        return redirect('login')

    if request.method == 'POST':
        form = OTPForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code'].strip()
            otp = EmailOTP.objects.filter(
                user=user,
                purpose=purpose,
                code=code,
                used=False
            ).order_by('-created_at').first()

            if otp is None or otp.is_expired():
                messages.error(request, 'Invalid or expired OTP code.')
            else:
                otp.used = True
                otp.save()
                if not user.is_active:
                    user.is_active = True
                    user.save()

                login(request, user)
                request.session.pop('otp_user_id', None)
                request.session.pop('otp_purpose', None)
                messages.success(request, 'OTP verified successfully. Welcome!')
                return redirect('dashboard')
    else:
        form = OTPForm()

    return render(request, 'otp_verify.html', {
        'form': form,
        'purpose': purpose,
        'user_email': user.email,
    })