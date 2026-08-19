from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid

class WorkerProfile(models.Model):
    """Extended profile for workers (informal workers)"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='worker_profile')
    
    # Basic Info
    phone_number = models.CharField(max_length=20)
    country = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    
    # Skills
    primary_skill = models.CharField(max_length=200, help_text="e.g., Housekeeping, Plumbing, Cooking")
    secondary_skills = models.TextField(blank=True, help_text="Comma-separated skills")
    years_experience = models.IntegerField(default=0)
    
    # Verification Status
    is_verified = models.BooleanField(default=False)
    verification_rating = models.FloatField(default=0, validators=[MinValueValidator(0), MaxValueValidator(5)])
    
    # Blockchain
    wallet_address = models.CharField(max_length=100, blank=True, null=True)
    badge_count = models.IntegerField(default=0)
    
    # Media
    profile_picture = models.ImageField(upload_to='workers/profiles/', blank=True, null=True)
    skill_video = models.FileField(upload_to='workers/videos/', blank=True, null=True, help_text="Video demonstrating your skill")
    skill_photos = models.JSONField(default=list, blank=True, help_text="Array of photo URLs")
    
    # Stats
    jobs_completed = models.IntegerField(default=0)
    total_earnings = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    average_rating = models.FloatField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.primary_skill}"
    
    def get_full_name(self):
        return f"{self.user.first_name} {self.user.last_name}"
    
    def get_skills_list(self):
        skills = [self.primary_skill]
        if self.secondary_skills:
            skills.extend([s.strip() for s in self.secondary_skills.split(',')])
        return skills

class EmployerProfile(models.Model):
    """Extended profile for employers"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employer_profile')
    company_name = models.CharField(max_length=200)
    company_description = models.TextField(blank=True)
    phone_number = models.CharField(max_length=20)
    country = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.company_name

class SkillVerification(models.Model):
    """Skill verification requests"""
    VERIFICATION_STATUS = [
        ('pending', 'Pending Review'),
        ('ai_review', 'AI Processing'),
        ('human_review', 'Human Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]
    
    worker = models.ForeignKey(WorkerProfile, on_delete=models.CASCADE, related_name='verifications')
    skill_name = models.CharField(max_length=200)
    
    # Media
    video = models.FileField(upload_to='verifications/videos/')
    photos = models.JSONField(default=list, blank=True)
    description = models.TextField(help_text="Describe what you're showing in the video")
    
    # Status
    status = models.CharField(max_length=20, choices=VERIFICATION_STATUS, default='pending')
    ai_score = models.FloatField(default=0)
    human_rating = models.FloatField(default=0)
    human_comment = models.TextField(blank=True)
    
    # Blockchain
    badge_token_id = models.CharField(max_length=100, blank=True, null=True)
    transaction_hash = models.CharField(max_length=100, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.worker.user.username} - {self.skill_name} ({self.status})"

class Job(models.Model):
    """Job postings from employers"""
    JOB_STATUS = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    employer = models.ForeignKey(EmployerProfile, on_delete=models.CASCADE, related_name='jobs')
    title = models.CharField(max_length=200)
    description = models.TextField()
    required_skills = models.JSONField(default=list, help_text="List of required skills")
    location = models.CharField(max_length=200, blank=True, help_text="Optional: location or remote")
    
    # Budget
    budget_min = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    budget_max = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_negotiable = models.BooleanField(default=True)
    
    # Details
    duration_days = models.IntegerField(default=7)
    spots_available = models.IntegerField(default=1)
    
    status = models.CharField(max_length=20, choices=JOB_STATUS, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.title} - {self.employer.company_name}"

class JobApplication(models.Model):
    """Worker applications to jobs"""
    APPLICATION_STATUS = [
        ('pending', 'Pending'),
        ('shortlisted', 'Shortlisted'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
    ]
    
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    worker = models.ForeignKey(WorkerProfile, on_delete=models.CASCADE, related_name='applications')
    cover_letter = models.TextField(blank=True)
    proposed_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    status = models.CharField(max_length=20, choices=APPLICATION_STATUS, default='pending')
    employer_rating = models.FloatField(default=0, validators=[MinValueValidator(0), MaxValueValidator(5)])
    employer_feedback = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.worker.user.username} -> {self.job.title}"

class SkillBadge(models.Model):
    """Blockchain-verified skill badges"""
    worker = models.ForeignKey(WorkerProfile, on_delete=models.CASCADE, related_name='badges')
    skill_name = models.CharField(max_length=200)
    verification = models.ForeignKey(SkillVerification, on_delete=models.CASCADE, related_name='badges')
    rating = models.FloatField(default=0)
    
    # Blockchain
    token_id = models.CharField(max_length=100, unique=True)
    contract_address = models.CharField(max_length=100)
    transaction_hash = models.CharField(max_length=100)
    ipfs_hash = models.CharField(max_length=100)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.worker.user.username} - {self.skill_name} (Token: {self.token_id})"

class Notification(models.Model):
    """User notifications"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"