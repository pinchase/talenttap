from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    # Public
    path('', views.index, name='index'),
    path('jobs/', views.browse_jobs, name='browse_jobs'),
    path('job/<int:job_id>/', views.job_detail, name='job_detail'),
    path('workers/', views.worker_directory, name='worker_directory'),
    path('worker/<int:worker_id>/', views.worker_profile_public, name='worker_profile_public'),
    
    # Auth
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/worker/', views.register_worker, name='register_worker'),
    path('register/employer/', views.register_employer, name='register_employer'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Worker
    path('worker/dashboard/', views.worker_dashboard, name='worker_dashboard'),
    path('worker/verify/', views.verify_skill, name='verify_skill'),
    path('worker/badges/', views.worker_badges, name='worker_badges'),
    path('worker/jobs/', views.worker_jobs, name='worker_jobs'),
    path('worker/jobs/<int:job_id>/apply/', views.apply_job, name='apply_job'),
    
    # Employer
    path('employer/dashboard/', views.employer_dashboard, name='employer_dashboard'),
    path('employer/post/', views.post_job, name='post_job'),
    path('employer/applications/', views.employer_applications, name='employer_applications'),
    path('employer/applications/<int:application_id>/', views.review_application, name='review_application'),
    
    # Notifications
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    
    # Settings
    path('settings/', views.profile_settings, name='settings'),
    
    # API
    path('api/workers/', views.api_worker_search, name='api_worker_search'),
    path('api/stats/', views.api_job_stats, name='api_job_stats'),
]