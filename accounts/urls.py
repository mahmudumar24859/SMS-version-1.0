from django.urls import path, include
from .views import send_student_results, download_all_student_reports, AccountantListView, accountant_add_view, edit_accountant, delete_accountant, validate_username, register, profile, profile_single, admin_panel, profile_update, change_password, staff_add_view, edit_staff, LecturerListView, delete_staff, sectional_head_add_view, edit_sectional_head, SectionalHeadListView, delete_sectional_head, class_teacher_add_view, edit_class_teacher, ClassTeacherListView, delete_class_teacher, student_add_view, edit_student, StudentListView, delete_student, DepartmentStudentListView, broad_sheet, generate_broad_sheet_pdf, generate_cumulative_result_pdf, cumulative_broad_sheet, generate_cumulative_broad_sheet_pdf, SubjectTermResult, ProgramTermSubjects, SubjectTermPDF, SubjectCumulativeResult, ProgramSubjects, SubjectCumulativePDF, email_cummulative_result, admin_send_cummulative_result, students_in_class_cummulative, send_student_cummulative_results, ManageSchoolFeesItemsListView, ManageSchoolFeesItemsCreateView, ManageSchoolFeesItemsUpdateView, ManageSchoolFeesItemsDeleteView, ProgramListView, StudentsListView, update_student_discount, edit_student_discount, delete_student_discount, assign_scholarship, manage_student_school_fees, edit_student_fee, delete_student_fee, fee_report, fee_report_pdf, import_students_view, get_students_by_program

from . import views

urlpatterns = [
    path('', include('django.contrib.auth.urls')),
    path('admin_panel/', admin_panel, name='admin_panel'),

    path('profile/', profile, name='profile'),
    path('profile/<int:id>/detail/', profile_single, name='profile_single'),
    path('setting/', profile_update, name='edit_profile'),
    path('change_password/', change_password, name='change_password'),

    path('accountants/', AccountantListView.as_view(), name='accountant_list'),
    path('accountant/add/', accountant_add_view, name='add_accountant'),
    path('accountant/<int:pk>/edit/', edit_accountant, name='accountant_edit'),
    path('accountants/<int:pk>/delete/', delete_accountant, name='accountant_delete'),

    path('lecturers/', LecturerListView.as_view(), name='lecturer_list'),
    path('lecturer/add/', staff_add_view, name='add_lecturer'),
    path('staff/<int:pk>/edit/', edit_staff, name='staff_edit'),
    path('lecturers/<int:pk>/delete/', delete_staff, name='lecturer_delete'),

    path('students/', StudentListView.as_view(), name='student_list'),
    path('class_teachers/', ClassTeacherListView.as_view(), name='class_teachers'),
    path('sectional_heads/', SectionalHeadListView.as_view(), name='sectional_heads'),
    path('department/<str:department_name>/', views.department_users_view, name='department_users'),

    # URL to list all departments
    path('generate_pdf/<str:department_name>/', views.generate_pdf_for_department, name='generate_pdf_for_department'),

    path('generate_student_report/<int:student_id>/', views.generate_student_report_pdf, name='generate_student_report'),
    path('email_result/<int:student_id>/', views.email_result, name='email_result'),
    path('email_cummulative_result/<int:student_id>/', views.email_cummulative_result, name='email_cummulative_result'),
    path('broad_sheet/', broad_sheet, name='broad_sheet'),
    path('generate/<int:pk>/generate_broad_sheet_pdf/', generate_broad_sheet_pdf, name='generate_broad_sheet_pdf'),
    path('download-all-reports/', views.download_all_student_reports, name='download_all_student_reports'),

    path('generate_cumulative_report_pdf/<int:student_id>/', views.generate_cumulative_result_pdf, name='generate_cumulative_report_pdf'),
    path('cumulative_broad_sheet/', cumulative_broad_sheet, name='cumulative_broad_sheet'),
    path('generate_cumulative/<int:pk>/generate_cumulative_broad_sheet_pdf/', generate_cumulative_broad_sheet_pdf, name='generate_cumulative_broad_sheet_pdf'),

    path('subject_term_result/', SubjectTermResult, name='subject_term_result'),
    path('subjects_term/<int:pk>/', ProgramTermSubjects.as_view(), name='program_term_subjects'),
    path('subject_term/<int:pk>/pdf/', SubjectTermPDF.as_view(), name='subject_term_pdf'),

    path('subject_result/', SubjectCumulativeResult, name='subject_result'),
    path('subjects_cumulative/<int:pk>/', ProgramSubjects.as_view(), name='program_subjects'),
    path('subject_cumulative/<int:pk>/pdf/', SubjectCumulativePDF.as_view(), name='subject_cumulative_pdf'),

    path('sectional_head/add/', sectional_head_add_view, name='add_sectional_head'),
    path('class_teacher/add/', class_teacher_add_view, name='add_class_teacher'),
    path('students_list/', views.student_list, name='student_lists'),
    path('change_class_teacher_department/', views.change_class_teacher_department, name='change_class_teacher_department'),
    path('remove_class_teacher_from_department/', views.remove_class_teacher_from_department, name='remove_class_teacher_from_department'),
    path('student/<int:student_id>/', views.student_detail, name='student_detail'),

    path('student/add/', student_add_view, name='add_student'),
    path('student/<int:pk>/edit/', edit_student, name='student_edit'),
    path('class_teacher/<int:pk>/edit/', edit_class_teacher, name='class_teacher_edit'),
    path('edit_sectional_head/<int:pk>/edit/', edit_sectional_head, name='edit_sectional_head'),
    path('students/<int:pk>/delete/', delete_student, name='student_delete'),
    path('sectional_head/<int:pk>/delete/', delete_sectional_head, name='sectional_head_delete'),
    path('class_teacher/<int:pk>/delete/', delete_class_teacher, name='class_teacher_delete'),

    path('ajax/validate-username/', validate_username, name='validate_username'),

    path('register/', register, name='register'),

    path('admin_view/', views.admin_view, name='admin_view'),
    path('admin_send_result/', views.admin_send_result, name='admin_send_result'),
    path('students_in_class/<int:department_id>/', views.students_in_class, name='students_in_class'),
    path('admin_send_result_cummulative/', views.admin_send_cummulative_result, name='admin_send_cummulative_result'),
    path('students_in_class_cummulative/<int:department_id>/', views.students_in_class_cummulative, name='students_in_class_cummulative'),
    path('students_in_department/<int:department_id>/', views.students_in_department, name='students_in_department'),
    path('send-results/', send_student_results, name='send_student_results'),
    path('send-cummulative-results/', send_student_cummulative_results, name='send_student_cummulative_results'),
    path('department_students/', DepartmentStudentListView.as_view(), name='department_student_list'),
    path('fee-items/', ManageSchoolFeesItemsListView.as_view(), name='fee_items_list'),
    path('fee-items/new/', ManageSchoolFeesItemsCreateView.as_view(), name='fee_items_new'),
    path('fee-items/<int:pk>/edit/', ManageSchoolFeesItemsUpdateView.as_view(), name='fee_items_edit'),
    path('fee-items/<int:pk>/delete/', ManageSchoolFeesItemsDeleteView.as_view(), name='fee_items_delete'),
    path('programs/', ProgramListView.as_view(), name='program_list'),
    path('programs/<int:program_id>/students/', StudentsListView.as_view(), name='student_list_by_program'),
    path('students/<int:student_id>/update-discount/', update_student_discount, name='update_student_discount'),
    path('students/discount/<int:pk>/edit/', edit_student_discount, name='edit_student_discount'),
    path('students/discount/<int:pk>/delete/', delete_student_discount, name='delete_student_discount'),
    path('assign-scholarship/<int:student_id>/', assign_scholarship, name='assign_scholarship'),
    path('students/<int:student_id>/manage-fees/', manage_student_school_fees, name='manage_student_school_fees'),
    path('edit-student-fee/<int:fee_id>/', edit_student_fee, name='edit_student_fee'),
    path('delete-student-fee/<int:fee_id>/', delete_student_fee, name='delete_student_fee'),
    path('reports/student-payments/', fee_report, name='student_payment_report'),
    path('fee-report/pdf/', fee_report_pdf, name='fee_report_pdf'),
    path('departments/', views.DepartmentListView.as_view(), name='department_list'),
    path('programs/<int:pk>/users/', views.DepartmentUserListView.as_view(), name='department_user_list'),
    path('import-students/', import_students_view, name='import_students'),
    path('get_students_by_program/<int:program_id>/', get_students_by_program, name='get_students_by_program'),
    path('programs/<int:pk>/users/pdf/', views.generate_pdf, name='program_user_list_pdf'),
]
