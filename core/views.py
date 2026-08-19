from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q
from django.core.paginator import Paginator
from .models import *
from .forms import *
import json
import uuid

# ============================================================
# AUTHENTICATION VIEWS
# ============================================================

def index(request):
    """Homepage"""
    worker_count = WorkerProfile.objects.count()
    job_count = Job.objects.filter(status='open').count()
    verified_count = WorkerProfile.objects.filter(is_verified=True).count()
    
    recent_jobs = Job.objects.filter(status='open').order_by('-created_at')[:6]
    
    context = {
        'worker_count': worker_count,
        'job_count': job_count,
        'verified_count': verified_count,
        'recent_jobs': recent_jobs,
    }
    return render(request, 'index.html', context)

def login_view(request):
    """User login"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'auth/login.html')

def logout_view(request):
    """User logout"""
    logout(request)
    return redirect('index')

def register_worker(request):
    """Worker registration"""
    if request.method == 'POST':
        form = WorkerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome {user.username}! Please complete your profile.')
            return redirect('worker_dashboard')
    else:
        form = WorkerRegistrationForm()
    return render(request, 'auth/register_worker.html', {'form': form})

def register_employer(request):
    """Employer registration"""
    if request.method == 'POST':
        form = EmployerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome {user.username}! Start posting jobs.')
            return redirect('employer_dashboard')
    else:
        form = EmployerRegistrationForm()
    return render(request, 'auth/register_employer.html', {'form': form})

# ============================================================
# WORKER DASHBOARD
# ============================================================

@login_required
def dashboard(request):
    """Redirect to appropriate dashboard"""
    try:
        worker = WorkerProfile.objects.get(user=request.user)
        return redirect('worker_dashboard')
    except WorkerProfile.DoesNotExist:
        try:
            employer = EmployerProfile.objects.get(user=request.user)
            return redirect('employer_dashboard')
        except EmployerProfile.DoesNotExist:
            return redirect('index')

@login_required
def worker_dashboard(request):
    """Worker dashboard"""
    try:
        worker = WorkerProfile.objects.get(user=request.user)
    except WorkerProfile.DoesNotExist:
        return redirect('register_worker')
    
    # Statistics
    total_badges = SkillBadge.objects.filter(worker=worker).count()
    total_applications = JobApplication.objects.filter(worker=worker).count()
    pending_applications = JobApplication.objects.filter(worker=worker, status='pending').count()
    
    # Recent verifications
    recent_verifications = SkillVerification.objects.filter(worker=worker).order_by('-created_at')[:5]
    
    # Job recommendations (based on skills)
    worker_skills = worker.get_skills_list()
    recommended_jobs = Job.objects.filter(
        status='open',
        required_skills__overlap=worker_skills
    ).order_by('-created_at')[:5]
    
    context = {
        'worker': worker,
        'total_badges': total_badges,
        'total_applications': total_applications,
        'pending_applications': pending_applications,
        'recent_verifications': recent_verifications,
        'recommended_jobs': recommended_jobs,
    }
    return render(request, 'worker/dashboard.html', context)

@login_required
def verify_skill(request):
    """Submit skill for verification"""
    try:
        worker = WorkerProfile.objects.get(user=request.user)
    except WorkerProfile.DoesNotExist:
        return redirect('register_worker')
    
    if request.method == 'POST':
        form = SkillVerificationForm(request.POST, request.FILES)
        if form.is_valid():
            verification = form.save(commit=False)
            verification.worker = worker
            verification.status = 'pending'
            verification.save()
            messages.success(request, 'Skill verification submitted! We\'ll review it shortly.')
            return redirect('worker_dashboard')
    else:
        form = SkillVerificationForm()
    
    context = {
        'worker': worker,
        'form': form,
    }
    return render(request, 'worker/verify_skill.html', context)

@login_required
def worker_badges(request):
    """View all badges earned"""
    try:
        worker = WorkerProfile.objects.get(user=request.user)
    except WorkerProfile.DoesNotExist:
        return redirect('register_worker')
    
    badges = SkillBadge.objects.filter(worker=worker).order_by('-created_at')
    
    context = {
        'worker': worker,
        'badges': badges,
    }
    return render(request, 'worker/badges.html', context)

@login_required
def worker_jobs(request):
    """View and apply to jobs"""
    try:
        worker = WorkerProfile.objects.get(user=request.user)
    except WorkerProfile.DoesNotExist:
        return redirect('register_worker')
    
    # Get all open jobs
    jobs = Job.objects.filter(status='open').order_by('-created_at')
    
    # Filter by skill match
    skill_filter = request.GET.get('skill', '')
    if skill_filter:
        jobs = jobs.filter(required_skills__icontains=skill_filter)
    
    # Pagination
    paginator = Paginator(jobs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get applied jobs
    applied_job_ids = JobApplication.objects.filter(
        worker=worker
    ).values_list('job_id', flat=True)
    
    context = {
        'worker': worker,
        'page_obj': page_obj,
        'applied_job_ids': applied_job_ids,
        'skill_filter': skill_filter,
    }
    return render(request, 'worker/jobs.html', context)

@login_required
def apply_job(request, job_id):
    """Apply to a job"""
    try:
        worker = WorkerProfile.objects.get(user=request.user)
    except WorkerProfile.DoesNotExist:
        return redirect('register_worker')
    
    job = get_object_or_404(Job, id=job_id, status='open')
    
    # Check if already applied
    existing = JobApplication.objects.filter(job=job, worker=worker).first()
    if existing:
        messages.warning(request, 'You already applied to this job.')
        return redirect('worker_jobs')
    
    if request.method == 'POST':
        proposed_price = request.POST.get('proposed_price', 0)
        cover_letter = request.POST.get('cover_letter', '')
        
        application = JobApplication.objects.create(
            job=job,
            worker=worker,
            proposed_price=proposed_price,
            cover_letter=cover_letter,
            status='pending'
        )
        
        # Create notification for employer
        Notification.objects.create(
            user=job.employer.user,
            title='New Application',
            message=f'{worker.get_full_name()} applied to {job.title}',
            link=f'/employer/applications/{application.id}/'
        )
        
        messages.success(request, 'Application submitted successfully!')
        return redirect('worker_jobs')
    
    context = {
        'worker': worker,
        'job': job,
    }
    return render(request, 'worker/apply_job.html', context)

# ============================================================
# EMPLOYER DASHBOARD
# ============================================================

@login_required
def employer_dashboard(request):
    """Employer dashboard"""
    try:
        employer = EmployerProfile.objects.get(user=request.user)
    except EmployerProfile.DoesNotExist:
        return redirect('register_employer')
    
    # Statistics
    total_jobs = Job.objects.filter(employer=employer).count()
    open_jobs = Job.objects.filter(employer=employer, status='open').count()
    total_applications = JobApplication.objects.filter(job__employer=employer).count()
    completed_jobs = Job.objects.filter(employer=employer, status='completed').count()
    
    # Recent jobs
    recent_jobs = Job.objects.filter(employer=employer).order_by('-created_at')[:5]
    
    context = {
        'employer': employer,
        'total_jobs': total_jobs,
        'open_jobs': open_jobs,
        'total_applications': total_applications,
        'completed_jobs': completed_jobs,
        'recent_jobs': recent_jobs,
    }
    return render(request, 'employer/dashboard.html', context)

@login_required
def post_job(request):
    """Post a new job"""
    try:
        employer = EmployerProfile.objects.get(user=request.user)
    except EmployerProfile.DoesNotExist:
        return redirect('register_employer')
    
    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.employer = employer
            job.save()
            messages.success(request, 'Job posted successfully!')
            return redirect('employer_dashboard')
    else:
        form = JobForm()
    
    context = {
        'employer': employer,
        'form': form,
    }
    return render(request, 'employer/post_job.html', context)

@login_required
def employer_applications(request):
    """View all applications for employer's jobs"""
    try:
        employer = EmployerProfile.objects.get(user=request.user)
    except EmployerProfile.DoesNotExist:
        return redirect('register_employer')
    
    applications = JobApplication.objects.filter(
        job__employer=employer
    ).order_by('-created_at')
    
    context = {
        'employer': employer,
        'applications': applications,
    }
    return render(request, 'employer/applications.html', context)

@login_required
def review_application(request, application_id):
    """Review and update application status"""
    application = get_object_or_404(
        JobApplication, 
        id=application_id, 
        job__employer__user=request.user
    )
    
    if request.method == 'POST':
        status = request.POST.get('status')
        rating = request.POST.get('rating', 0)
        feedback = request.POST.get('feedback', '')
        
        application.status = status
        if rating:
            application.employer_rating = float(rating)
        application.employer_feedback = feedback
        application.save()
        
        # Create notification for worker
        Notification.objects.create(
            user=application.worker.user,
            title=f'Application Update: {application.job.title}',
            message=f'Your application was {status}.',
            link=f'/worker/jobs/'
        )
        
        messages.success(request, 'Application updated successfully!')
        return redirect('employer_applications')
    
    context = {
        'application': application,
    }
    return render(request, 'employer/review_application.html', context)

# ============================================================
# JOB SEARCH VIEWS
# ============================================================

def browse_jobs(request):
    """Browse all open jobs"""
    jobs = Job.objects.filter(status='open').order_by('-created_at')
    
    # Filter by skill
    skill = request.GET.get('skill', '')
    if skill:
        jobs = jobs.filter(required_skills__icontains=skill)
    
    # Filter by location
    location = request.GET.get('location', '')
    if location:
        jobs = jobs.filter(location__icontains=location)
    
    paginator = Paginator(jobs, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'skill': skill,
        'location': location,
    }
    return render(request, 'browse_jobs.html', context)

def job_detail(request, job_id):
    """View job details"""
    job = get_object_or_404(Job, id=job_id, status='open')
    
    # Check if user has applied
    has_applied = False
    if request.user.is_authenticated:
        try:
            worker = WorkerProfile.objects.get(user=request.user)
            has_applied = JobApplication.objects.filter(job=job, worker=worker).exists()
        except WorkerProfile.DoesNotExist:
            pass
    
    context = {
        'job': job,
        'has_applied': has_applied,
    }
    return render(request, 'job_detail.html', context)

# ============================================================
# WORKER DIRECTORY
# ============================================================

def worker_directory(request):
    """Browse verified workers"""
    workers = WorkerProfile.objects.filter(is_verified=True).order_by('-verification_rating')
    
    # Filter by skill
    skill = request.GET.get('skill', '')
    if skill:
        workers = workers.filter(primary_skill__icontains=skill)
    
    paginator = Paginator(workers, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'skill': skill,
    }
    return render(request, 'worker_directory.html', context)

@login_required
def worker_profile_public(request, worker_id):
    """Public view of worker profile"""
    worker = get_object_or_404(WorkerProfile, id=worker_id, is_verified=True)
    badges = SkillBadge.objects.filter(worker=worker)
    
    context = {
        'worker': worker,
        'badges': badges,
    }
    return render(request, 'worker_profile_public.html', context)

# ============================================================
# API ENDPOINTS (JSON)
# ============================================================

def api_worker_search(request):
    """API endpoint for searching workers"""
    query = request.GET.get('q', '')
    skill = request.GET.get('skill', '')
    
    workers = WorkerProfile.objects.filter(is_verified=True)
    
    if query:
        workers = workers.filter(
            Q(user__username__icontains=query) |
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(primary_skill__icontains=query)
        )
    
    if skill:
        workers = workers.filter(primary_skill__icontains=skill)
    
    data = []
    for worker in workers[:20]:
        data.append({
            'id': worker.id,
            'name': worker.get_full_name(),
            'skill': worker.primary_skill,
            'rating': worker.verification_rating,
            'badges': worker.badge_count,
            'jobs_completed': worker.jobs_completed,
        })
    
    return JsonResponse(data, safe=False)

def api_job_stats(request):
    """API endpoint for job statistics"""
    stats = {
        'total_workers': WorkerProfile.objects.count(),
        'verified_workers': WorkerProfile.objects.filter(is_verified=True).count(),
        'open_jobs': Job.objects.filter(status='open').count(),
        'total_earnings': JobApplication.objects.filter(status='completed').aggregate(
            total=models.Sum('proposed_price')
        )['total'] or 0,
    }
    return JsonResponse(stats)

# ============================================================
# NOTIFICATION VIEWS
# ============================================================

@login_required
def notifications(request):
    """View user notifications"""
    notifications = Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')
    
    # Mark as read
    notifications.filter(is_read=False).update(is_read=True)
    
    context = {
        'notifications': notifications,
    }
    return render(request, 'notifications.html', context)

@login_required
def mark_notification_read(request, notification_id):
    """Mark a notification as read"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    return JsonResponse({'status': 'ok'})

# ============================================================
# SETTINGS
# ============================================================

@login_required
def profile_settings(request):
    """User profile settings"""
    user = request.user
    
    try:
        worker = WorkerProfile.objects.get(user=user)
        profile_type = 'worker'
        profile = worker
    except WorkerProfile.DoesNotExist:
        try:
            employer = EmployerProfile.objects.get(user=user)
            profile_type = 'employer'
            profile = employer
        except EmployerProfile.DoesNotExist:
            return redirect('index')
    
    if request.method == 'POST':
        # Update basic info
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.save()
        
        # Update profile
        if profile_type == 'worker':
            profile.phone_number = request.POST.get('phone_number', profile.phone_number)
            profile.country = request.POST.get('country', profile.country)
            profile.city = request.POST.get('city', profile.city)
            profile.primary_skill = request.POST.get('primary_skill', profile.primary_skill)
            profile.years_experience = request.POST.get('years_experience', profile.years_experience)
            profile.save()
        else:
            profile.phone_number = request.POST.get('phone_number', profile.phone_number)
            profile.country = request.POST.get('country', profile.country)
            profile.city = request.POST.get('city', profile.city)
            profile.company_name = request.POST.get('company_name', profile.company_name)
            profile.save()
        
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile_settings')
    
    context = {
        'user': user,
        'profile': profile,
        'profile_type': profile_type,
    }
    return render(request, 'settings.html', context)