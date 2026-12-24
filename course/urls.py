from django.urls import path
from .views import *
from .views import register_all_subjects


urlpatterns = [
    # Program urls
    path('', program_view, name='programs'),
    path('<int:pk>/detail/', program_detail, name='program_detail'),
    path('add/', program_add, name='add_program'),
    path('<int:pk>/edit/', program_edit, name='edit_program'),
    path('<int:pk>/delete/', program_delete, name='program_delete'),

    # Subject urls
    path('subject/<slug>/detail/', subject_single, name='subject_detail'),
    path('<int:pk>/subject/add/', subject_add, name='subject_add'),
    path('subject/<slug>/edit/', subject_edit, name='edit_subject'),
    path('subject/<slug>/delete', subject_delete, name='delete_subject'),

    # SubjectAllocation urls
    path('subject/assign/', SubjectAllocationFormView.as_view(), name='subject_allocation'),
    path('subject/allocated/', subject_allocation_view, name='subject_allocation_view'),
    path('allocated_subject/<int:pk>/edit/', edit_allocated_subject, name='edit_allocated_subject'),
    path('subject/<int:pk>/deallocate/', deallocate_subject, name='subject_deallocate'),

    # File uploads urls
    path('subject/<slug>/documentations/upload/', handle_file_upload, name='upload_file_view'),
    path('subject/<slug>/documentations/<int:file_id>/edit/', handle_file_edit, name='upload_file_edit'),
    path('subject/<slug>/documentations/<int:file_id>/delete/', handle_file_delete, name='upload_file_delete'),

    # Video uploads urls
    path('subject/<slug>/video_tutorials/upload/', handle_video_upload, name='upload_video'),
    path('subject/<slug>/video_tutorials/<video_slug>/detail/', handle_video_single, name='video_single'),
    path('subject/<slug>/video_tutorials/<video_slug>/edit/', handle_video_edit, name='upload_video_edit'),
    path('subject/<slug>/video_tutorials/<video_slug>/delete/', handle_video_delete, name='upload_video_delete'),

    # subject registration
    path('subject/registration/', subject_registration, name='subject_registration'),
    path('subject/drop/', subject_drop, name='subject_drop'),
    
    path('my_subjects/', user_subject_list, name="user_subject_list"),
    
    path('register_all_subjects/', register_all_subjects, name='register_all_subjects'),
    path('deregister_all_subjects/', deregister_all_subjects, name='deregister_all_subjects'),
]
