from django.http.response import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.http import Http404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.views.generic import CreateView, ListView, UpdateView, DeleteView
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, PasswordChangeForm
from .decorators import lecturer_required, student_required, admin_required, class_teacher_required
from course.models import Subject
from result.models import TakenSubject
from app.models import Session, Term
from .forms import *
from .models import *
from django.http import FileResponse
from reportlab.lib.pagesizes import letter, portrait, A4, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageTemplate, Frame
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.graphics.shapes import Drawing, Line
from io import BytesIO
from django.forms import formset_factory
from reportlab.lib.units import inch
from django.db.models import Avg, Max, Min, Count
from django.core.mail import EmailMessage
from reportlab.lib.pagesizes import A6
from django.template.loader import get_template
from django.conf import settings
from decimal import Decimal
page_width, page_height = A4
from django.views import View
from collections import defaultdict
from django.template.loader import get_template
# from xhtml2pdf import pisa
from django.urls import reverse_lazy
import zipfile


def validate_username(request):
    username = request.GET.get("username", None)
    data = {
        "is_taken": User.objects.filter(username__iexact = username).exists()
    }
    return JsonResponse (data)


def register(request):
    if request.method == 'POST':
        form = StudentAddForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created successfuly.')
        else:
            messages.error(request, 'Somthing is not correct, please fill all fields correctly.')
    else:
        form = StudentAddForm(request.POST)
    return render(request, "registration/register.html", {'form': form})


@login_required
def profile(request):
    """ Show profile of any user that fire out the request """
    try:
        current_session = get_object_or_404(Session, is_current_session=True)
        current_term = get_object_or_404(Term, is_current_term=True, session=current_session)

    except Term.MultipleObjectsReturned and Term.DoesNotExist and Session.DoesNotExist:
        raise Http404

    if request.user.is_lecturer:
        subjects = Subject.objects.filter(allocated_subject__teacher__pk=request.user.id).filter(
            term=current_term)
        return render(request, 'accounts/profile.html', {
            'title': request.user.get_full_name,
            "subjects": subjects,
            'current_session': current_session,
            'current_term': current_term,
        })
    elif request.user.is_student:
        level = Student.objects.get(student__pk=request.user.id)
        subjects = TakenSubject.objects.filter(student__student__id=request.user.id)
        context = {
            'title': request.user.get_full_name,
            'subjects': subjects,
            'level': level,
            'current_session': current_session,
            'current_term': current_term,
        }
        return render(request, 'accounts/profile.html', context)
    else:
        staff = User.objects.filter(is_lecturer=True)
        return render(request, 'accounts/profile.html', {
            'title': request.user.get_full_name,
            "staff": staff,
            'current_session': current_session,
            'current_term': current_term,
        })


@login_required
@admin_required
def profile_single(request, id):
    """ Show profile of any selected user """
    if request.user.id == id:
        return redirect("/profile/")

    current_session = get_object_or_404(Session, is_current_session=True)
    current_term = get_object_or_404(Term, is_current_term=True, session=current_session)
    user = User.objects.get(pk=id)
    if user.is_lecturer:
        subjects = Subject.objects.filter(allocated_subject__teacher__pk=id).filter(term=current_term)
        context = {
            'title': user.get_full_name,
            "user": user,
            "user_type": "Lecturer",
            "subjects": subjects,
            'current_session': current_session,
            'current_term': current_term,
        }
        return render(request, 'accounts/profile_single.html', context)
    elif user.is_student:
        student = Student.objects.get(student__pk=id)
        subjects = TakenSubject.objects.filter(student__student__id=id)
        context = {
            'title': user.get_full_name,
            'user': user,
            "user_type": "student",
            'subjects': subjects,
            'student': student,
            'current_session': current_session,
            'current_term': current_term,
        }
        return render(request, 'accounts/profile_single.html', context)
    else:
        context = {
            'title': user.get_full_name,
            "user": user,
            "user_type": "superuser",
            'current_session': current_session,
            'current_term': current_term,
        }
        return render(request, 'accounts/profile_single.html', context)


@login_required
@admin_required
def admin_panel(request):
    return render(request, 'setting/admin_panel.html', {})


@login_required
def profile_update(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the error(s) below.')
    else:
        form = ProfileUpdateForm(instance=request.user)
    return render(request, 'setting/profile_info_change.html', {
        'title': 'Setting | NUURUL HUDA SMS',
        'form': form,
    })


@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the error(s) below. ')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'setting/password_change.html', {
        'form': form,
    })


@login_required
@admin_required
def sectional_head_add_view(request):
    if request.method == 'POST':
        form = SectionHeadAddForm(request.POST)
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        if form.is_valid():
            form.save()
            messages.success(request, 'Account for ' + first_name + ' ' + last_name + ' has been created.')
            return redirect('sectional_heads')
        else:
            messages.error(request, 'Correct the error(s) below.')
    else:
        form = SectionHeadAddForm()

    return render(request, 'accounts/add_sectional_head.html', {
        'title': "Add Sectional Head | NUURUL HUDA SMS",
        'form': form
    })


@login_required
@admin_required
def edit_sectional_head(request, pk):
    instance = get_object_or_404(User, is_section_head=True, pk=pk)

    if request.method == 'POST':
        # Handle form submissions
        form = SectionHeadUpdateForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, f'Sectional Head {instance.get_full_name} has been updated.')
            return redirect('sectional_heads')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        # Load the form
        form = SectionHeadUpdateForm(instance=instance)

    return render(request, 'accounts/edit_sectional_head.html', {
        'title': 'Edit Profile | NUURUL HUDA SMS',
        'form': form,
    })


@method_decorator([login_required, admin_required], name='dispatch')
class SectionalHeadListView(ListView):
    template_name = "accounts/sectional_head_list.html"
    # paginate_by = 10  # if pagination is desired

    queryset = User.objects.filter(is_section_head=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "Sectional Heads | NUURUL HUDA SMS"
        return context


@login_required
@admin_required
def delete_sectional_head(request, pk):
    head = get_object_or_404(User, pk=pk)
    full_name = head.get_full_name
    head.delete()
    messages.success(request, 'Sectional Head ' + full_name + ' has been deleted.')
    return redirect('sectional_heads')


@login_required
@admin_required
def class_teacher_add_view(request):
    if request.method == 'POST':
        form = ClassTeacherAddForm(request.POST)
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        if form.is_valid():
            form.save()
            messages.success(request, 'Account for ' + first_name + ' ' + last_name + ' has been created.')
            return redirect('class_teachers')
        else:
            messages.error(request, 'Correct the error(s) below.')
    else:
        form = ClassTeacherAddForm()

    return render(request, 'accounts/add_class_teacher.html', {
        'title': "Add Class Teacher | NUURUL HUDA SMS",
        'form': form
    })


@login_required
@admin_required
def edit_class_teacher(request, pk):
    instance = get_object_or_404(User, is_class_teacher=True, pk=pk)

    if request.method == 'POST':
        form = StudentUpdateForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, f'Class Teacher {instance.get_full_name} has been updated.')
            return redirect('class_teachers')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = StudentUpdateForm(instance=instance)

    return render(request, 'accounts/edit_class_teacher.html', {
        'title': 'Edit-profile | NUURUL HUDA SMS',
        'form': form,
    })



@method_decorator([login_required, admin_required], name='dispatch')
class ClassTeacherListView(ListView):
    template_name = "accounts/class_teacher_list.html"
    # paginate_by = 10  # if pagination is desired

    def get_queryset(self):
        queryset = ClassTeacher.objects.all()
        query = self.request.GET.get('teacher_id')
        if query is not None:
            queryset = queryset.filter(Q(department=query))
        # Order the queryset by department name
        queryset = queryset.order_by('department__title')  # Replace 'name' with the actual field for department name
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "Class Teachers | NUURUL HUDA SMS"
        return context


@login_required
@admin_required
def change_class_teacher_department(request):
    if request.method == 'POST':
        form = ClassTeacherChangeDepartmentForm(request.POST)
        if form.is_valid():
            class_teacher = form.cleaned_data['class_teacher']
            new_department = form.cleaned_data['new_department']

            class_teacher.department = new_department
            class_teacher.save()

            return redirect('class_teachers')
    else:
        form = ClassTeacherChangeDepartmentForm()

    return render(request, 'change_class_teacher_department.html', {'form': form})


@login_required
@admin_required
def remove_class_teacher_from_department(request):
    if request.method == 'POST':
        form = ClassTeacherRemoveDepartmentForm(request.POST)
        if form.is_valid():
            class_teacher = form.cleaned_data['class_teacher']

            class_teacher.department = None
            class_teacher.save()

            return redirect('class_teachers')
    else:
        form = ClassTeacherRemoveDepartmentForm()

    return render(request, 'remove_class_teacher_from_department.html', {'form': form})


@login_required
@admin_required
def delete_class_teacher(request, pk):
    class_teacher = get_object_or_404(ClassTeacher, pk=pk)
    class_teacher.delete()
    messages.success(request, 'Class Teacher has been deleted.')
    return redirect('class_teachers')


@login_required
@admin_required
def accountant_add_view(request):
    if request.method == 'POST':
        form = AccountantAddForm(request.POST)
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        if form.is_valid():
            form.save()
            messages.success(request, "Account for accountant " + first_name + ' ' + last_name + " has been created.")
            return redirect("accountant_list")
    else:
        form = AccountantAddForm()

    context = {
        'title': 'Accountant Add | NUURUL HUDA SMS',
        'form': form,
    }

    return render(request, 'accounts/add_accountant.html', context)



@login_required
@admin_required
def edit_accountant(request, pk):
    instance = get_object_or_404(User, is_accountant=True, pk=pk)
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=instance)
        full_name = instance.get_full_name
        if form.is_valid():
            form.save()

            messages.success(request, 'Accountant ' + full_name + ' has been updated.')
            return redirect('accountant_list')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = ProfileUpdateForm(instance=instance)
    return render(request, 'accounts/edit_accountant.html', {
        'title': 'Edit Accountant | NUURUL HUDA SMS',
        'form': form,
    })


@method_decorator([login_required, admin_required], name='dispatch')
class AccountantListView(ListView):
    queryset = User.objects.filter(is_accountant=True)
    template_name = "accounts/accountant_list.html"
    # paginate_by = 10  # if pagination is desired

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "Accountants | NUURUL HUDA SMS"
        return context


@login_required
@admin_required
def delete_accountant(request, pk):
    accountant = get_object_or_404(User, pk=pk)
    full_name = accountant.get_full_name
    accountant.delete()
    messages.success(request, 'Accountant ' + full_name + ' has been deleted.')
    return redirect('accountant_list')


@login_required
@admin_required
def staff_add_view(request):
    if request.method == 'POST':
        form = StaffAddForm(request.POST)
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        if form.is_valid():
            form.save()
            messages.success(request, "Account for teacher " + first_name + ' ' + last_name + " has been created.")
            return redirect("lecturer_list")
    else:
        form = StaffAddForm()

    context = {
        'title': 'Teacher Add | NUURUL HUDA SMS',
        'form': form,
    }

    return render(request, 'accounts/add_staff.html', context)


@login_required
@admin_required
def edit_staff(request, pk):
    instance = get_object_or_404(User, is_lecturer=True, pk=pk)
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=instance)
        full_name = instance.get_full_name
        if form.is_valid():
            form.save()

            messages.success(request, 'Teacher ' + full_name + ' has been updated.')
            return redirect('lecturer_list')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = ProfileUpdateForm(instance=instance)
    return render(request, 'accounts/edit_lecturer.html', {
        'title': 'Edit Teacher | NUURUL HUDA SMS',
        'form': form,
    })


@method_decorator([login_required, admin_required], name='dispatch')
class LecturerListView(ListView):
    queryset = User.objects.filter(is_lecturer=True)
    template_name = "accounts/lecturer_list.html"
    # paginate_by = 10  # if pagination is desired

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "Teachers | NUURUL HUDA SMS"
        return context


@login_required
@admin_required
def delete_staff(request, pk):
    lecturer = get_object_or_404(User, pk=pk)
    full_name = lecturer.get_full_name
    lecturer.delete()
    messages.success(request, 'Teacher ' + full_name + ' has been deleted.')
    return redirect('lecturer_list')

@login_required
@admin_required
def student_add_view(request):
    if request.method == 'POST':
        form = StudentAddForm(request.POST)
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        if form.is_valid():
            form.save()
            messages.success(request, 'Account for ' + first_name + ' ' + last_name + ' has been created.')
            return redirect('student_list')
        else:
            messages.error(request, 'Correct the error(s) below.')
    else:
        form = StudentAddForm()

    return render(request, 'accounts/add_student.html', {
        'title': "Add Student | NUURUL HUDA SMS",
        'form': form
    })


@login_required
@admin_required
def edit_student(request, pk):
    instance = get_object_or_404(User, is_student=True, pk=pk)

    if request.method == 'POST':
        form = StudentUpdateForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, f'Student {instance.get_full_name} has been updated.')
            return redirect('student_list')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = StudentUpdateForm(instance=instance)

    return render(request, 'accounts/edit_student.html', {
        'title': 'Edit-profile | NUURUL HUDA SMS',
        'form': form
    })



@method_decorator([login_required, admin_required], name='dispatch')
class StudentListView(ListView):
    template_name = "accounts/student_list.html"
    # paginate_by = 10  # if pagination is desired


    def get_queryset(self):
        queryset = Student.objects.all()
        query = self.request.GET.get('student_id')
        if query is not None:
            queryset = queryset.filter(Q(level=query))
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "Students | NUURUL HUDA SMS"
        return context


@login_required
@admin_required
def delete_student(request, pk):
    student = get_object_or_404(Student, pk=pk)
    student.delete()
    messages.success(request, 'Student has been deleted.')
    return redirect('student_list')


from course.models import Program
@login_required
@admin_required
def department_list_view(request):
    departments = Program.objects.all()

    if 'department_name' in request.GET:
        department_name = request.GET['department_name']
        return redirect('department_users', department_name=department_name)

    return render(request, 'department_list.html', {'departments': departments})


@login_required
@admin_required
def department_users_view(request, department_name):
    department = get_object_or_404(Program, title=department_name)
    users_in_department = User.objects.filter(department=department).order_by('username').filter(is_student=True)

    departments = Program.objects.all()

    if 'department_name' in request.GET:
        department_name = request.GET['department_name']
        return redirect('department_users', department_name=department_name)

    return render(request, 'department_users.html', {'departments': departments, 'department': department, 'users_in_department': users_in_department})


@login_required
@admin_required
def admin_view(request):
    programs = Program.objects.all()
    return render(request, 'admin_view.html', {'programs': programs})


@login_required
@admin_required
def admin_send_result(request):
    programs = Program.objects.all()
    return render(request, 'admin_send_result.html', {'programs': programs})


def generate_pdf_for_department(request, department_name):
    current_term = Term.objects.get(is_current_term=True)
    current_session = Session.objects.get(is_current_session=True)

    department = Program.objects.get(title=department_name)
    users_in_department = User.objects.filter(department=department).order_by('username').filter(is_student=True)

    # Create a BytesIO buffer to receive the PDF data
    buffer = BytesIO()

    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    elements = []

    custom_text = [
        "NUURUL HUDA ISLAMIC SCHOOLS",
        "Motto: LIGHT & GUIDANCE",
        "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
        "CLASS MEMBERS",
    ]

    custom_text_style = getSampleStyleSheet()['Normal']
    # custom_text_style.alignment = 1  # Center alignment for all lines
    custom_text_style_first_line = getSampleStyleSheet()['Heading1']
    # custom_text_style_first_line.fontSize = 16  # Bigger font size for the first line
    # custom_text_style_first_line.alignment = 1  # Center alignment for the first line

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)
        custom_text_paragraphs.append(Spacer(1, 12))


    logo_and_text = []

    logo = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=100, height=70)
    logo_and_text.append(logo)

    combined_table = Table([[logo_and_text, custom_text_paragraphs]], colWidths=[2 * doc.width / 8, 6 * doc.width / 8])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)

    custom_text = [
        'Term: ' + str(current_term),
        'Session: ' + str(current_session),
        "Class: " + str(department),
    ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style.alignment = 1  # Center alignment for all lines

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    custom_text_table = Table([custom_text_paragraphs], colWidths=[doc.width/3]*3)  # Adjust column widths

    elements.append(custom_text_table)

    user_data = [['S/N', 'Admission No', 'Full Name', 'Email', 'Phone']]
    count = 0
    for user in users_in_department:
        user_data.append([count+1, user.username.upper(), user.get_full_name.upper(), user.email.lower(), user.phone])

        count += 1
    user_table = Table(user_data)
    user_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.white),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    elements.append(user_table)
    styles = getSampleStyleSheet()
    total_users = users_in_department.count()
    summary = Paragraph(f"Total Students: {total_users}", styles['Normal'])
    elements.append(summary)
    # Build the PDF document
    doc.build(elements)

    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"users_in_{department_name}.pdf")


@login_required
@class_teacher_required
def student_list(request):
    try:
        class_teacher = ClassTeacher.objects.get(teacher=request.user)
    except ClassTeacher.DoesNotExist:
        return redirect('home')

    department = class_teacher.department

    students = Student.objects.filter(student__department=department)

    return render(request, 'students_list.html', {'students': students})


@login_required
@class_teacher_required
def student_detail(request, student_id):
    try:
        student = Student.objects.get(id=student_id)
    except Student.DoesNotExist:
        return redirect('home')

    if request.method == 'POST':
        traits_form = StudentTraitsForm(request.POST)
        if traits_form.is_valid():
            student.days_absent = traits_form.cleaned_data['days_absent']
            student.comments = traits_form.cleaned_data['comment']
            student.save()
            return redirect('student_lists')
    else:
        # Initialize the form with the student's existing data
        initial_data = {
            'days_absent': student.days_absent,
            'comment': student.comments,
        }
        traits_form = StudentTraitsForm(initial=initial_data)

    return render(request, 'student_details.html', {'student': student, 'traits_form': traits_form})

@login_required
@admin_required
def students_in_class(request, department_id):
    programs = Program.objects.all()
    program = Program.objects.get(pk=department_id)
    students = Student.objects.filter(student__department=program)

    return render(request, 'email_result.html', {'programs':programs, 'students': students, 'program': program})

@login_required
@admin_required
def students_in_department(request, department_id):
    programs = Program.objects.all()
    program = Program.objects.get(pk=department_id)
    students = Student.objects.filter(student__department=program)

    return render(request, 'students_in_department.html', {'programs':programs, 'students': students, 'program': program})

@login_required
@admin_required
def admin_send_cummulative_result(request):
    programs = Program.objects.all()
    return render(request, 'admin_send_cummulative_result.html', {'programs': programs})


@login_required
@admin_required
def students_in_class_cummulative(request, department_id):
    programs = Program.objects.all()
    program = Program.objects.get(pk=department_id)
    students = Student.objects.filter(student__department=program)

    return render(request, 'email_cummulative_result.html', {'programs':programs, 'students': students, 'program': program})



def generate_student_report_pdf(request, student_id):
    current_term = Term.objects.get(is_current_term=True)
    current_session = Session.objects.get(is_current_session=True)

    student = get_object_or_404(Student, id=student_id)
    taken_subjects = TakenSubject.objects.filter(
        student__student__id=student.student.id,
        subject__term=current_term,
        total__isnull=False,
        total__gt=0  # Assuming scores are greater than zero
    )

    class_teacher = None
    if student.student.department:
        try:
            class_teacher = ClassTeacher.objects.get(department=student.student.department)
        except ClassTeacher.DoesNotExist:
            pass

    # Create a file-like buffer to receive PDF data.
    buffer = BytesIO()

    # Create the PDF object using the buffer.
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=10, leftMargin=10, topMargin=7, bottomMargin=7)

    border_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal', showBoundary=1)

    # Customize the border style
    border_frame.bottomPadding = 0.5 * inch
    border_frame.borderColor = colors.blue  # Set border color to blue
    border_frame.borderWidth = 2  # Border width

    template = PageTemplate(id='border', frames=[border_frame])
    doc.addPageTemplates([template])


    styles = getSampleStyleSheet()

    elements = []

    custom_text = [
        "NUURUL HUDA ISLAMIC SCHOOLS",
        "Motto: LIGHT & GUIDANCE",
        "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
    ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Heading1']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    # Create a container for the logo and text
    logo_and_text = []


    logo = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=90, height=55)
    logo_and_text.append(logo)

    logo_and_text1 = []
    student_picture_path = student.student.picture.path
    pic = Image(student_picture_path, width=70, height=70)

    logo_and_text1.append(pic)

    combined_table = Table([[logo_and_text, custom_text_paragraphs, logo_and_text1]], colWidths=[2.2 * doc.width / 12, 7.8 * doc.width / 12, 2 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)

    total_score_sum = 0
    for subject in taken_subjects:
        subject_data = [
            subject.subject.title,
            subject.c_a,
            subject.exam,
            subject.total,
            subject.grade,
            subject.comment,
            subject.subject.taken_subjects.aggregate(Min('total'))['total__min'],
            subject.subject.taken_subjects.aggregate(Max('total'))['total__max'],
            round(subject.subject.taken_subjects.aggregate(Avg('total'))['total__avg'], 2),
            subject.subject.taken_subjects.filter(total__gt=0).count(),  # This is the count of students with scores greater than zero
            subject.position,
        ]
        total_score_sum += subject.total

    # Calculate class statistics based on subjects with scores
    students_in_department = Student.objects.filter(student__department=student.student.department)
    total_score_sum1 = 0
    lowest_in_class = float('inf')
    highest_in_class = float('-inf')

    for student_in_dept in students_in_department:
        student_subjects = TakenSubject.objects.filter(student=student_in_dept, subject__term=current_term, total__isnull=False, total__gt=0)

        student_total_average = student_subjects.aggregate(Avg('total'))['total__avg']

        if student_total_average is not None:
            total_score_sum1 += student_total_average

        if student_total_average is not None:
            lowest_in_class = min(lowest_in_class, student_total_average)

        if student_total_average is not None:
            highest_in_class = max(highest_in_class, student_total_average)

    class_average = total_score_sum1 / students_in_department.count() if students_in_department.count() > 0 else 0

    total_score_sum = total_score_sum

    student_total_average = total_score_sum / len(taken_subjects) if len(taken_subjects) > 0 else 0

    next_term_begins = current_term.next_term_begins

    custom_text = [
        'Name: ' + student.student.get_full_name.upper(),
        'Admission No.: ' + student.student.username,
        'Term: ' + str(current_term) + ' Term',
    ]

    custom_text1 = [
        'Session: ' + str(current_session),
        'Class: ' + str(student.student.department),
        f"Total Score: {total_score_sum:.2f}",
    ]

    final_average_subject = TakenSubject(total=student_total_average)

    # Get the grade for the final average using the get_grade function in TakenSubject
    final_average_grade = final_average_subject.get_grade(student_total_average)

    custom_text2 = [
        f"Class Average: {class_average:.2f}",
        f"Highest in Class: {highest_in_class:.2f}",
        f"Lowest in Class: {lowest_in_class:.2f}",
        ]

    custom_text3 = [
        f"Final Ave: {student_total_average:.2f}",
        f"Final Grade: {final_average_grade}",
        f"Days Absent: {student.days_absent}",
        ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Normal']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    custom_text_paragraphs1 = []
    for text in custom_text1:
        custom_text_paragraph1 = Paragraph(text, custom_text_style_first_line if text == custom_text1[0] else custom_text_style)
        custom_text_paragraphs1.append(custom_text_paragraph1)

    custom_text_paragraphs2 = []
    for text in custom_text2:
        custom_text_paragraph2 = Paragraph(text, custom_text_style_first_line if text == custom_text2[0] else custom_text_style)
        custom_text_paragraphs2.append(custom_text_paragraph2)

    custom_text_paragraphs3 = []
    for text in custom_text3:
        custom_text_paragraph3 = Paragraph(text, custom_text_style_first_line if text == custom_text3[0] else custom_text_style)
        custom_text_paragraphs3.append(custom_text_paragraph3)

    logo_and_text = []

    student_picture_path = student.student.picture.path

    logo = Image(student_picture_path, width=70, height=70)
    logo_and_text.append(logo)

    combined_table = Table([[custom_text_paragraphs, custom_text_paragraphs1, custom_text_paragraphs2, custom_text_paragraphs3]], colWidths=[5 * doc.width / 12, 2.5 * doc.width / 12, 2.5 * doc.width / 12, 2 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)


    # Create a table for subject results based on subjects with scores
    data = [['Subject', 'C_A', 'Exam', 'Total', 'GRD', 'Lowest Score', 'Highest Score', 'Class Average','POS', 'Out of',  'Comment']]
    total_score_sum = 0
    for subject in taken_subjects:
        subject_data = [
            subject.subject.title,
            subject.c_a,
            subject.exam,
            subject.total,
            subject.grade,
            subject.subject.taken_subjects.aggregate(Min('total'))['total__min'],
            subject.subject.taken_subjects.aggregate(Max('total'))['total__max'],
            round(subject.subject.taken_subjects.aggregate(Avg('total'))['total__avg'], 2),
            subject.position,
            subject.subject.taken_subjects.filter(total__gt=0).count(),  # This is the count of students with scores greater than zero
            subject.comment,
        ]
        total_score_sum += subject.total
        data.append(subject_data)

    # Create a custom style for the "Lowest Score" header cell with two lines of text
    custom_style = ParagraphStyle(name="CustomHeaderStyle", alignment=1)  # Center alignment
    custom_style.leading = 8
    custom_style.textColor = colors.green

    # Create the "Lowest Score" header cell with two lines of text
    lowest_score_header = Paragraph("Low<br />in<br />Class", custom_style)
    highest_score_header = Paragraph("High<br />in<br />Class", custom_style)
    class_ave = Paragraph("Class<br />Ave", custom_style)

    # Add the custom header cell to the table data
    data[0][5] = lowest_score_header
    data[0][6] = highest_score_header
    data[0][7] = class_ave

    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.white),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ])
    )

    header_style = [
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.green),  # White text color for the header row
    ]

    subject_column_style = [
        ('TEXTCOLOR', (0, 0), (0, -1), colors.green),  # White text color for the subject column
    ]

    # Apply the styles to the table
    table.setStyle(TableStyle(header_style))  # Apply header style to the header row
    table.setStyle(TableStyle(subject_column_style, colWidths=[1.5 * inch]))  # Apply subject column style

    elements.append(table)

    # Create a custom table to split the first line of text into two parts
    first_line_table = Table([
        [Paragraph("GRADE DETAILS:", styles['Normal']), None, Paragraph("Total No. of Students: " + str(students_in_department.count()), styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])

    # Add the custom table to the elements list
    elements.append(first_line_table)

    # Add the second line of text
    elements.append(Paragraph("A1 = 90-100, B2 = 80-89, B3 = 75-79, C4 = 70-74, C5 = 65-69, C6 = 60-64, P = 50-59, F9 = 0-49", styles['Normal']))


    elements.append(Paragraph("SCALE", styles['Heading4']))
    table1 = Table([
        [Paragraph("5 - Excellence Degree of Observable Trait", styles['Normal']), None, Paragraph("4 - Good Level of Observable Trait", styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])
    table2 = Table([
        [Paragraph("3 - Fair But Acceptable Level of Observable Trait", styles['Normal']), None, Paragraph("2 - Poor Level of Observable Trait", styles['Normal'])]
    ], colWidths=[6 * doc.width / 12, 1 * doc.width / 12, 5 * doc.width / 12])

    elements.append(table1)
    elements.append(table2)
    elements.append(Paragraph("1 - No Observable Trait", styles['Normal']))
    elements.append(Spacer(1,6))

    elements.append(Paragraph("CLASS TEACHER: " + class_teacher.teacher.get_full_name, styles['Normal']))
    if student.comments:
        elements.append(Paragraph("CLASS TEACHER'S COMMENT: " + student.comments, styles['Normal']))
    else:
        elements.append(Paragraph("CLASS TEACHER'S COMMENT: ", styles['Normal']))

    fourth_table_data = [
        ["HEAD TEACHER'S SIGN", Image('/home/teymcdgk/NHIS/static/img/head_teacher.png')],
    ]
    fifth_table_data = [
        ["NEXT TERM BEGINS: " + str(next_term_begins.strftime("%d, %B %Y"))],
    ]

    fourth_table = Table(fourth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    fifth_table = Table(fifth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    section2 = [fifth_table, fourth_table]
    elements.append(Table([section2], colWidths=[4 * inch, 4 * inch]))

    doc.build(elements)

    # Rewind the buffer.
    buffer.seek(0)

    # Set up the response to the browser.
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{student.student.get_full_name} {current_term} Term {current_session} Session Result.pdf"'

    return response


@login_required
@admin_required
def generate_cumulative_result_pdf(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    current_session = Session.objects.get(is_current_session=True)
    terms = Term.objects.filter(session=current_session)
    current_term = Term.objects.get(is_current_term=True)

    class_teacher = None
    if student.student.department:
        try:
            class_teacher = ClassTeacher.objects.get(department=student.student.department)
        except ClassTeacher.DoesNotExist:
            pass

    # Create the PDF object using the buffer
    buffer = BytesIO()

    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=10, leftMargin=10, topMargin=7, bottomMargin=7)
    border_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal', showBoundary=1)

    border_frame.bottomPadding = 0.5 * inch
    border_frame.borderColor = colors.blue
    border_frame.borderWidth = 2

    template = PageTemplate(id='border', frames=[border_frame])
    doc.addPageTemplates([template])
    # Define a frame for the content
    content_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')
    doc.addPageTemplates([PageTemplate(id='content', frames=[content_frame])])

    styles = getSampleStyleSheet()

    elements = []

    custom_text = [
        "NUURUL HUDA ISLAMIC SCHOOLS",
        "Motto: LIGHT & GUIDANCE",
        "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
        '<b>CUMULATIVE REPORT SHEET FOR ' + str(current_session) + ' ACADEMIC SESSION</b>',
    ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Heading1']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    # Create a container for the logo and text
    logo_and_text = []

    logo = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=90, height=55)
    logo_and_text.append(logo)

    logo_and_text1 = []
    student_picture_path = student.student.picture.path
    pic = Image(student_picture_path, width=70, height=70)
    logo_and_text1.append(pic)

    combined_table = Table([[logo_and_text, custom_text_paragraphs, logo_and_text1]], colWidths=[2.2 * doc.width / 12, 7.8 * doc.width / 12, 2 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)

    custom_text = [
        'Name: ' + student.student.get_full_name.upper(),
        'Admission No.: ' + student.student.username,
        'Term: ' + str(current_term) + ' Term',
    ]

    custom_text1 = [
        'Session: ' + str(current_session),
        'Class: ' + str(student.student.department),
        "No. in Class: ",
    ]

    custom_text2 = [
        "Class Average: ",
        "Highest in Class: ",
        "Lowest in Class: ",
        ]

    custom_text3 = [
        "Final Ave: ",
        "Final Grade: ",
        "Days Absent: " + str(student.days_absent),
        ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Normal']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    custom_text_paragraphs1 = []
    for text in custom_text1:
        custom_text_paragraph1 = Paragraph(text, custom_text_style_first_line if text == custom_text1[0] else custom_text_style)
        custom_text_paragraphs1.append(custom_text_paragraph1)


    custom_text_paragraphs3 = []
    for text in custom_text3:
        custom_text_paragraph3 = Paragraph(text, custom_text_style_first_line if text == custom_text3[0] else custom_text_style)
        custom_text_paragraphs3.append(custom_text_paragraph3)

    combined_table = Table([[custom_text_paragraphs, custom_text_paragraphs1, custom_text_paragraphs3]], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 3.5 * doc.width / 12, 1.5 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    taken_subjects = TakenSubject.objects.filter(
            student__student__id=student.student.id,
            subject__term=current_term
        ).exclude(c_a=0, exam=0, total=0)

    cumulative_result_data = [
        ["Subject", "CA", "Exam", "Total", "1st", "2nd", "Ave", "GRD", "POS", "Out of", "Low", "High", "C Ave", "Comm"]
    ]

    # Create a custom style for the "Lowest Score" header cell with two lines of text
    custom_style = ParagraphStyle(name="CustomHeaderStyle", alignment=1)  # Center alignment
    custom_style.leading = 8
    custom_style.textColor = colors.white

    # Create the "Lowest Score" header cell with two lines of text
    lowest_score_header = Paragraph("Low<br />in<br />Class", custom_style)
    highest_score_header = Paragraph("High<br />in<br />Class", custom_style)
    class_ave = Paragraph("Class<br />Ave", custom_style)
    first_term = Paragraph("1ST<br /> <br /> Term", custom_style)
    second_term = Paragraph("2ND<br /> <br /> Term", custom_style)
    comment = Paragraph("Comment", custom_style)
    out_of = Paragraph("Out<br /> <br />  of", custom_style)

    # Add the custom header cell to the table data
    cumulative_result_data[0][4] = first_term
    cumulative_result_data[0][5] = second_term
    cumulative_result_data[0][9] = out_of
    cumulative_result_data[0][10] = lowest_score_header
    cumulative_result_data[0][11] = highest_score_header
    cumulative_result_data[0][12] = class_ave
    cumulative_result_data[0][13] = comment

    # Create a dictionary to store subject data for all terms
    subject_data = {}
    total_subject_averages = 0
    subject_count = 0
    # Loop through the subjects of the current term (3rd term)
    for subject in taken_subjects:
        subject_title = subject.subject.title

        # Initialize subject data with zeros
        subject_data[subject_title] = {
            "Subject": subject_title,
            "CA": 0,
            "Exam": 0,
            "Total": 0,
            "1st Term": 0,
            "2nd Term": 0,
        }

    # Loop through the terms to collect data for each subject
    for term in terms:
        term_title = str(term)

        # Get all subjects for the current term
        subjects_in_term = TakenSubject.objects.filter(
            student__student__id=student.student.id,
            subject__term=term
        ).exclude(c_a=0, exam=0, total=0)

        # Update the subject data with scores for the current term
        for subject in subjects_in_term:
            subject_title = subject.subject.title
            if subject_title in subject_data:
                subject_data[subject_title]["CA"] = subject.c_a
                subject_data[subject_title]["Exam"] = subject.exam
                subject_data[subject_title]["Total"] = subject.total

                # Calculate the 1st Term and 2nd Term Totals
                if term_title == "First":
                    subject_data[subject_title]["1st Term"] = subject.total
                elif term_title == "Second":
                    subject_data[subject_title]["2nd Term"] = subject.total

    students_in_department = Student.objects.filter(student__department=student.student.department)

    # Create a dictionary to store the average scores of each student in each subject across all terms
    student_subject_averages = {}

    # Loop through all students in the department
    for student_in_department in students_in_department:
        student_name = student_in_department.student

        # Get all subjects taken by the current student across all terms
        taken_subjects = TakenSubject.objects.filter(student__student__id=student_in_department.student.id)

        # Create a dictionary to store the average scores of each subject for the current student
        subject_averages = {}

        # Loop through all subjects taken by the current student
        for subject in taken_subjects:
            subject_title = subject.subject.title

            # Get all scores of the current subject for the current student across all terms
            scores = TakenSubject.objects.filter(
                student__student__id=student_in_department.student.id,
                subject__title=subject_title,
                total__gt=0  # Exclude scores of zero
            ).values_list('total', flat=True)

            # Calculate the average score for the current subject
            if scores:
                average_score = sum(scores) / len(scores)
                subject_averages[subject_title] = round(average_score, 2)

        # Add the subject averages for the current student to the dictionary
        student_subject_averages[student_name] = subject_averages

    # Create a dictionary to store the average of averages for each student
    average_of_averages = {}

    # Iterate through each student in the department
    for std, subject_averages in student_subject_averages.items():
        # Calculate the average of the averages for the current student
        total_avg_sum = sum(subject_averages.values())
        count = len(subject_averages)
        avg_of_avg = total_avg_sum / count if count > 0 else 0

        # Store the result in the dictionary
        average_of_averages[std] = round(avg_of_avg, 2)

    # Initialize variables to store the highest and lowest averages
    highest_average_in_class = float('-inf')
    lowest_average_in_class = float('inf')

    # Iterate through each student in the average_of_averages dictionary
    for std, avg in average_of_averages.items():
        # Check if the current average is higher than the current highest average
        if avg > highest_average_in_class:
            highest_average_in_class = avg

        # Check if the current average is lower than the current lowest average
        if avg < lowest_average_in_class:
            lowest_average_in_class = avg


    all_subjects = set()
    for student_averages in student_subject_averages.values():
        all_subjects.update(student_averages.keys())

    # Initialize dictionaries to store highest and lowest averages for each subject
    highest_averages = {}
    lowest_averages = {}
    subject_avg_of_avgs = {}

    # Calculate highest and lowest averages for each subject
    for subject in all_subjects:
        total_avg_sum = 0
        count = 0
        highest_average = float('-inf')
        lowest_average = float('inf')

        for student_averages in student_subject_averages.values():
            if subject in student_averages:
                total_avg_sum += student_averages[subject]
                count += 1

        if count > 0:
            subject_avg_of_avgs[subject] = round(total_avg_sum / count, 2)
        else:
            subject_avg_of_avgs[subject] = 0

        for std, averages in student_subject_averages.items():
            if subject in averages:
                average = averages[subject]
                if average > highest_average:
                    highest_average = average
                if average < lowest_average:
                    lowest_average = average
        highest_averages[subject] = highest_average
        lowest_averages[subject] = lowest_average

    # Calculate the Average, Lowest, and Highest Scores
    for subject_title, data in subject_data.items():
        # Calculate the average score across all terms
        total_scores = [data["Total"], data["1st Term"], data["2nd Term"]]
        total_scores = [score for score in total_scores if score != 0]
        # average_score = sum(total_scores) / len(total_scores) if total_scores else 0
        average_score = sum(total_scores) / 3 if total_scores else 0
        data["Average"] = round(average_score, 2)

        subject_avg = subject_avg_of_avgs.get(data["Subject"], 0)
        subject_avg = round(subject_avg, 2)

        average_score = data["Average"]
        if average_score >= 90:
            data["Grade"] = "A1"
            data["Comments"] = "Distinction"
        elif average_score >= 80:
            data["Grade"] = "B2"
            data["Comments"] = "Excellent"
        elif average_score >= 75:
            data["Grade"] = "B3"
            data["Comments"] = "Very Good"
        elif average_score >= 70:
            data["Grade"] = "C4"
            data["Comments"] = "Credit"
        elif average_score >= 65:
            data["Grade"] = "C5"
            data["Comments"] = "Credit"
        elif average_score >= 60:
            data["Grade"] = "C6"
            data["Comments"] = "Credit"
        elif average_score >= 50:
            data["Grade"] = "P"
            data["Comments"] = "Pass"
        elif average_score < 50:
            data["Grade"] = "F"
            data["Comments"] = "Fail"
        else:
            data["Grade"] = "NG"
            data["Comments"] = "None"

        # Add the subject data to the cumulative result table data
        cumulative_result_data.append([
            data["Subject"],
            data["CA"],
            data["Exam"],
            data["Total"],
            data["1st Term"],
            data["2nd Term"],
            data["Average"],
            data["Grade"],
            "",  # Leave Position empty for now
            '',
            '', #lowest average
            '', #highest average
            subject_avg,
            data["Comments"]
        ])

        total_subject_averages += data["Average"]
        subject_count += 1

    for subject in all_subjects:
        highest_average = float('-inf')
        lowest_average = float('inf')
        for std, averages in student_subject_averages.items():
            if subject in averages:
                average = averages[subject]
                if average > highest_average:
                    highest_average = average
                if average < lowest_average:
                    lowest_average = average
        highest_averages[subject] = highest_average
        lowest_averages[subject] = lowest_average

    # Fill in placeholders for lowest and highest averages in cumulative_result_data
    for row in cumulative_result_data[1:]:
        subject = row[0]
        row[10] = lowest_averages.get(subject, "")  # Fill in lowest average placeholder
        row[11] = highest_averages.get(subject, "")

    student_positions = []
    for subject in all_subjects:
        # Sort students based on their average scores for the current subject
        sorted_students = sorted(student_subject_averages.items(), key=lambda x: x[1].get(subject, 0), reverse=True)

        position = 0
        prev_average = None

        # Iterate through sorted students and update positions
        for std, averages in sorted_students:
            if subject in averages:
                average = averages[subject]
                if average != prev_average:
                    prev_average = average
                    position += 1

                # Add student ID, subject title, and position to student_positions list
                student_positions.append({
                    'student_id': std.id,
                    'subject_title': subject,
                    'position': position
                })

    for x in cumulative_result_data[1:]:  # Exclude the header row
        subject_title = x[0]  # Assuming subject title is at index 0
        position = 0
        total_students_in_subject = 0

        # Search for the subject in the student_positions dictionary
        for d in student_positions:
            if d['student_id'] == student.student.id and d['subject_title'] == subject_title:
                position = d['position']
            if d['subject_title'] == subject_title:
                total_students_in_subject += 1

        # Update the position in the cumulative result data at index 8
        x[8] = position
        # Update the 'out of' column at index 9 with the total number of students in the subject
        x[9] = total_students_in_subject


    final_average = round(total_subject_averages / subject_count, 2) if subject_count > 0 else 0

    total_subject_avg = 0
    total_subject_count = len(subject_avg_of_avgs)

    # Iterate through each subject average and add it to the total
    for subject, avg in subject_avg_of_avgs.items():
        total_subject_avg += avg

    # Calculate the average of all averages
    average_of_all_averages = total_subject_avg / total_subject_count

    # Round the average to two decimal places
    average_of_all_averages = round(average_of_all_averages, 2)

    if final_average >= 90:
        custom_text3[1] = 'Final Grade: A1'
    elif final_average >= 80:
        custom_text3[1] = 'Final Grade: B2'
    elif final_average >= 75:
        custom_text3[1] = 'Final Grade: B3'
    elif final_average >= 70:
        custom_text3[1] = 'Final Grade: C4'
    elif final_average >= 65:
        custom_text3[1] = 'Final Grade: C5'
    elif final_average >= 60:
        custom_text3[1] = 'Final Grade: C6'
    elif final_average >= 50:
        custom_text3[1] = 'Final Grade: P'
    elif final_average < 50:
        custom_text3[1] = 'Final Grade: F'
    else:
        custom_text3[1] = 'Final Grade: NG'

    # Update the custom_text3 list with the final average
    custom_text3[0] = f"Final Ave: {final_average}"
    custom_text2[0] = f"Class Average: {average_of_all_averages}"
    custom_text2[1] = f"Highest Ave. in Class: {highest_average_in_class}"
    custom_text2[2] = f"Lowest Ave. in Class: {lowest_average_in_class}"
    custom_text1[2] = f"No. in Class: {students_in_department.count()}"

    custom_text_paragraphs3 = []
    for text in custom_text3:
        custom_text_paragraph3 = Paragraph(text, custom_text_style_first_line if text == custom_text3[0] else custom_text_style)
        custom_text_paragraphs3.append(custom_text_paragraph3)

    custom_text_paragraphs2 = []
    for text in custom_text2:
        custom_text_paragraph2 = Paragraph(text, custom_text_style_first_line if text == custom_text2[0] else custom_text_style)
        custom_text_paragraphs2.append(custom_text_paragraph2)

    custom_text_paragraphs1 = []
    for text in custom_text1:
        custom_text_paragraph1 = Paragraph(text, custom_text_style_first_line if text == custom_text1[2] else custom_text_style)
        custom_text_paragraphs1.append(custom_text_paragraph1)

    combined_table = Table([[custom_text_paragraphs, custom_text_paragraphs1, custom_text_paragraphs2, custom_text_paragraphs3]], colWidths=[5 * doc.width / 12, 2.2 * doc.width / 12, 3 * doc.width / 12, 1.8 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)

    # Define a smaller font size
    small_font_size = 8

    # Create the cumulative result table with a header row
    cumulative_result_table = Table(cumulative_result_data, repeatRows=1)

    # Set table style
    styles = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), small_font_size),  # Set font size for all cells
    ])
    cumulative_result_table.setStyle(styles)

    students_in_department = Student.objects.filter(student__department=student.student.department)

    elements.append(cumulative_result_table)
    styles = getSampleStyleSheet()
    first_line_table = Table([
        [Paragraph("GRADE DETAILS:", styles['Normal']), None, Paragraph("Total No. of Students: " + str(students_in_department.count()), styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])

    # Add the custom table to the elements list
    elements.append(first_line_table)
    # Add the second line of text
    elements.append(Paragraph("[A1 = 90-100, B2 = 80-89, B3 = 75-79, C4 = 70-74, C5 = 65-69, C6 = 60-64, P = 50-59, F9 = 0-49]", styles['Normal']))

    elements.append(Paragraph("SCALE", styles['Heading4']))
    table1 = Table([
        [Paragraph("5 - Excellence Degree of Observable Trait", styles['Normal']), None, Paragraph("4 - Good Level of Observable Trait", styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])
    table2 = Table([
        [Paragraph("3 - Fair But Acceptable Level of Observable Trait", styles['Normal']), None, Paragraph("2 - Poor Level of Observable Trait", styles['Normal'])]
    ], colWidths=[6 * doc.width / 12, 1 * doc.width / 12, 5 * doc.width / 12])

    elements.append(table1)
    elements.append(table2)
    elements.append(Paragraph("1 - No Observable Trait", styles['Normal']))
    elements.append(Spacer(1,6))

    principal_remark = ""
    if final_average >= 50:
        principal_remark = "PROMOTED"
    elif final_average < 50:
        principal_remark = "REPEAT"
    else:
        principal_remark = "None"

    table3 = Table([
        [Paragraph("CLASS TEACHER: " + class_teacher.teacher.get_full_name.upper(), styles['Normal']), None, Paragraph(f"<b>HEAD TEACHER'S REMARK: {principal_remark}</b>", styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])

    elements.append(table3)
    elements.append(Paragraph("CLASS TEACHER'S COMMENT: " + student.comments, styles['Normal']))

    next_term_begins = current_term.next_term_begins
    fifth_table_data = [
        ["NEXT TERM BEGINS: " + str(next_term_begins.strftime("%B %d, %Y"))],
    ]

    fourth_table_data = [
        ["HEAD TEACHER'S SIGN", Image('/home/teymcdgk/NHIS/static/img/head_teacher.png')],
    ]

    fourth_table = Table(fourth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    fifth_table = Table(fifth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    section2 = [fifth_table, fourth_table]
    elements.append(Table([section2], colWidths=[4 * inch, 4 * inch]))

    doc.build(elements)

    # Seek to the beginning of the buffer
    buffer.seek(0)

    # Create an HttpResponse with the PDF attachment
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{student.student.get_full_name.upper()} {current_session} Session Cumulative Report Sheet Result.pdf"'

    return response



@login_required
def broad_sheet(request):
    is_admin = request.user.is_superuser

    if is_admin:
        # If the user is an admin, display all departments
        programs = Program.objects.all()
    else:
        # If the user is not an admin, check if they are a class teacher
        is_class_teacher = request.user.is_class_teacher

        if is_class_teacher:
            # If the user is a class teacher, display only their department
            class_teacher_department = request.user.get_class_teacher_department()
            programs = Program.objects.filter(id=class_teacher_department.id)
        else:
            # If the user is neither an admin nor a class teacher, handle accordingly
            # You can customize this part based on your requirements
            programs = Program.objects.none()

    return render(request, 'broad_sheet.html', {'programs': programs})


@login_required
def cumulative_broad_sheet(request):
    is_admin = request.user.is_superuser

    if is_admin:
        # If the user is an admin, display all classes
        programs = Program.objects.all()
    else:
        # If the user is not an admin, check if they are a class teacher
        is_class_teacher = request.user.is_class_teacher

        if is_class_teacher:
            # If the user is a class teacher, display only their class
            class_teacher_department = request.user.get_class_teacher_department()
            programs = Program.objects.filter(id=class_teacher_department.id)
        else:
            programs = Program.objects.none()

    return render(request, 'cum_broad_sheet.html', {'programs': programs})


@login_required
def SubjectTermResult(request):
    is_admin = request.user.is_superuser

    if is_admin:
        # If the user is an admin, display all classes
        programs = Program.objects.all()
    else:
        # If the user is not an admin, check if they are a class teacher
        is_class_teacher = request.user.is_class_teacher

        if is_class_teacher:
            # If the user is a class teacher, display only their class
            class_teacher_department = request.user.get_class_teacher_department()
            programs = Program.objects.filter(id=class_teacher_department.id)
        else:
            programs = Program.objects.none()
    return render(request, 'subject_term_result.html', {'programs': programs})


@login_required
def SubjectCumulativeResult(request):
    is_admin = request.user.is_superuser

    if is_admin:
        # If the user is an admin, display all classes
        programs = Program.objects.all()
    else:
        # If the user is not an admin, check if they are a class teacher
        is_class_teacher = request.user.is_class_teacher

        if is_class_teacher:
            # If the user is a class teacher, display only their class
            class_teacher_department = request.user.get_class_teacher_department()
            programs = Program.objects.filter(id=class_teacher_department.id)
        else:
            programs = Program.objects.none()
    return render(request, 'subject_result.html', {'programs': programs})



class ProgramTermSubjects(View):
    def get(self, request, pk):
        program = Program.objects.get(pk=pk)
        current_term = Term.objects.get(is_current_term=True)

        # Get all subjects associated with the program
        subjects = Subject.objects.filter(program=program, term=current_term)
        return render(request, 'program_term_subjects.html', {'program': program, 'subjects': subjects})


class ProgramSubjects(View):
    def get(self, request, pk):
        program = Program.objects.get(pk=pk)
        current_term = Term.objects.get(is_current_term=True)

        # Get all subjects associated with the program
        subjects = Subject.objects.filter(program=program, term=current_term)
        return render(request, 'program_subjects.html', {'program': program, 'subjects': subjects})


class SubjectTermPDF(View):
    def get(self, request, pk):
        # Get current session and term
        current_session = Session.objects.get(is_current_session=True)
        current_term = Term.objects.get(is_current_term=True)

        # Get subject and program
        subject = get_object_or_404(Subject, pk=pk)
        program = subject.program

        # Get students in the program
        students = Student.objects.filter(
            student__department=program,
            takensubject__subject=subject,  # Filter by the subject
            takensubject__total__gt=0       # Filter students with scores above zero
        ).distinct()

        # Create the PDF object using the buffer
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=10, leftMargin=10, topMargin=7, bottomMargin=7)

        # Define frames
        border_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal', showBoundary=1)
        content_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')

        # Add page template
        template = PageTemplate(id='border', frames=[border_frame])
        doc.addPageTemplates([template, PageTemplate(id='content', frames=[content_frame])])

        # Styles
        styles = getSampleStyleSheet()
        custom_text_style = styles['Normal']
        custom_text_style_first_line = styles['Heading1']

        # Custom text
        custom_text = [
            "NUURUL HUDA ISLAMIC SCHOOLS",
            "Motto: LIGHT & GUIDANCE",
            "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
            f"<b>SUBJECT RESULT OF {current_term.term.upper()} TERM {current_session} ACADEMIC SESSION</b>",
        ]

        # Create custom text paragraphs
        custom_text_paragraphs = [Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style) for text in custom_text]

        # Create a container for the logo and text
        logo_and_text = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=90, height=55)

        # Combine elements into a table
        combined_table = Table([[logo_and_text, custom_text_paragraphs]], colWidths=[2.2 * doc.width / 12, 9.8 * doc.width / 12])
        combined_table.setStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ])

        # Add elements to the document
        elements = [combined_table]

        # Define custom style
        style = styles['Normal']

        # Add subject title
        from reportlab.lib.styles import ParagraphStyle

        # Define a paragraph style with center alignment
        centered_style = ParagraphStyle(name='Centered', alignment=1)

        # Create the paragraph with the custom style
        paragraph = Paragraph(f"<b>SUBJECT: {subject.title.upper()}</b>" + f"<b> ({program.title.upper()})</b>", centered_style)

        # Add to elements
        elements.append(paragraph)

        # Add a space before the table
        elements.append(Spacer(1, 20))

        # Create a dictionary to store total scores for each student
        student_scores_by_term = defaultdict(dict)

        # Loop through each student
        for student in students:
            student_id = student.student.id

            # Get all TakenSubject instances for the current student and subject
            taken_subjects = TakenSubject.objects.filter(student__student__id=student_id, subject__title=subject.title, subject__term=current_term, total__isnull=False, total__gt=0)

            # Loop through each TakenSubject instance to get scores by term
            for taken_subject in taken_subjects:
                term_title = current_term
                total_score = taken_subject.total
                # Store the total score for the current student and term
                student_scores_by_term[student_id][term_title] = total_score

        # Create table headers
        headers = ["S/N", "Student ID", "Full Name", "Total Score", "Grade", "Position", 'Status', 'Comment']

        # Create table data (sample data)
        data = [headers]

        # Populate Student ID and Full Name columns with student data
        for index, student in enumerate(students, start=1):
            student_id = student.student.id
            username = student.student.username
            full_name = student.student.get_full_name

            # Initialize row data with Student ID and Full Name
            row_data = [str(index), username, full_name, "", "", "", "", '']

            # Check if the student ID has corresponding scores in the dictionary
            if student_id in student_scores_by_term:
                # Get the scores for the student
                scores = student_scores_by_term[student_id]

                # Check if the student has a score for the current subject
                if scores.get(current_term, 0) > 0:
                    # Append the score for the first term to the row data
                    score = scores[current_term]
                    row_data[3] = str(score)

                if score >= 90:
                    row_data[4] = 'A1'
                    row_data[-1] = 'Distiction'
                elif score >= 80:
                    row_data[4] = 'B2'
                    row_data[-1] = 'Excellent'
                elif score >= 75:
                    row_data[4] = 'B3'
                    row_data[-1] = 'Very Good'
                elif score >= 70:
                    row_data[4] = 'C4'
                    row_data[-1] = 'Credit'
                elif score >= 65:
                    row_data[4] = 'C5'
                    row_data[-1] = 'Credit'
                elif score >= 60:
                    row_data[4] = 'C6'
                    row_data[-1] = 'Credit'
                elif score >= 50:
                    row_data[4] = 'P'
                    row_data[-1] = 'Pass'
                elif score < 50:
                    row_data[4] = 'F'
                    row_data[-1] = 'Fail'
                else:
                    row_data[4] = 'NG'

                if score >= 50:
                    row_data[-2] = 'PASS'
                else:
                    row_data[-2] = 'FAIL'

            # Append the row data to the table data
            data.append(row_data)

        # Calculate positions based on average scores
        sorted_students = sorted(data[1:], key=lambda x: float(x[3]) if x[3] else 0, reverse=True)
        for index, student_data in enumerate(sorted_students, start=1):
            student_data[5] = str(index)

        # Append positions to the last row of the table
        data.append(row_data[5])

        # Build the table
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),
            ('BOX', (0, 0), (-1, -1), 0.25, colors.black),
        ]))

        # Add the table to the elements
        elements.append(table)

        # Get the total number of students
        total_students = len(students)
        # Create a paragraph for the total number of students
        total_students_paragraph = Paragraph(f"<b>Total Number of Students: {total_students}</b>", custom_text_style)
        elements.append(total_students_paragraph)

        # Build the document with elements
        doc.build(elements)

        # Get PDF content from buffer
        pdf_data = buffer.getvalue()
        buffer.close()

        # Return PDF as HTTP response
        response = HttpResponse(pdf_data, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{subject.title}_{current_term}_Term_Result.pdf"'
        return response


class SubjectCumulativePDF(View):
    def get(self, request, pk):
        # Get current session and term
        current_session = Session.objects.get(is_current_session=True)
        current_term = Term.objects.get(is_current_term=True)

        # Get subject and program
        subject = get_object_or_404(Subject, pk=pk)
        program = subject.program

        # Get students in the program
        students = Student.objects.filter(student__department=program)

        # Create the PDF object using the buffer
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=10, leftMargin=10, topMargin=7, bottomMargin=7)

        # Define frames
        border_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal', showBoundary=1)
        content_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')

        # Add page template
        template = PageTemplate(id='border', frames=[border_frame])
        doc.addPageTemplates([template, PageTemplate(id='content', frames=[content_frame])])

        # Styles
        styles = getSampleStyleSheet()
        custom_text_style = styles['Normal']
        custom_text_style_first_line = styles['Heading1']

        # Custom text
        custom_text = [
            "NUURUL HUDA ISLAMIC SCHOOLS",
            "Motto: LIGHT & GUIDANCE",
            "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
            f"<b>SUBJECT BROAD SHEET OF {current_session} ACADEMIC SESSION FOR {subject.title.upper()}</b>",
        ]

        # Create custom text paragraphs
        custom_text_paragraphs = [Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style) for text in custom_text]

        # Create a container for the logo and text
        logo_and_text = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=90, height=55)

        # Combine elements into a table
        combined_table = Table([[logo_and_text, custom_text_paragraphs]], colWidths=[2.2 * doc.width / 12, 9.8 * doc.width / 12])
        combined_table.setStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ])

        # Add elements to the document
        elements = [combined_table]

        # Define custom style
        style = styles['Normal']

        # Add subject title
        from reportlab.lib.styles import ParagraphStyle

        # Define a paragraph style with center alignment
        centered_style = ParagraphStyle(name='Centered', alignment=1)

        # Create the paragraph with the custom style
        paragraph = Paragraph(f"<b>SUBJECT: {subject.title.upper()}</b>" + f"<b> ({program.title.upper()})</b>", centered_style)

        # Add to elements
        elements.append(paragraph)

        # Add a space before the table
        elements.append(Spacer(1, 20))

        # Create a dictionary to store total scores for each student
        student_scores_by_term = defaultdict(dict)

        # Loop through each student
        for student in students:
            student_id = student.student.id

            # Get all TakenSubject instances for the current student and subject
            taken_subjects = TakenSubject.objects.filter(student__student__id=student_id, subject__title=subject.title)

            # Loop through each TakenSubject instance to get scores by term
            for taken_subject in taken_subjects:
                term_title = str(taken_subject.subject.term)
                total_score = taken_subject.total

                # Store the total score for the current student and term
                student_scores_by_term[student_id][term_title] = total_score

        # Create table headers
        headers = ["S/N", "Student ID", "Full Name", "1st Term", "2nd Term", "3rd Term", "Average", "Grade", "Position"]

        # Create table data (sample data)
        data = [headers]

        max_full_name_width = 10

        # Populate Student ID and Full Name columns with student data
        for index, student in enumerate(students, start=1):
            student_id = student.student.id
            username = student.student.username
            full_name = student.student.get_full_name

            if len(full_name) > max_full_name_width:
                full_name_lines = [full_name[i:i+max_full_name_width] for i in range(0, len(full_name), max_full_name_width)]
                full_name = '\n'.join(full_name_lines)

            # Initialize row data with Student ID and Full Name
            row_data = [str(index), username, full_name, "", "", "", "", "", ""]

            # Check if the student ID has corresponding scores in the dictionary
            if student_id in student_scores_by_term:
                # Get the scores for the student
                scores = student_scores_by_term[student_id]

                # Append the score for the first term to the row data
                first_term_score = scores.get("First", 0)
                if first_term_score > 0:
                    row_data[3] = str(first_term_score)
                else:
                    row_data[3] = ""  # Leave the cell blank if score is not above zero

                # Append the score for the second term to the row data
                second_term_score = scores.get("Second", 0)
                if second_term_score > 0:
                    row_data[4] = str(second_term_score)
                else:
                    row_data[4] = ""  # Leave the cell blank if score is not above zero

                # Append the score for the third term to the row data
                third_term_score = scores.get("Third", 0)
                if third_term_score > 0:
                    row_data[5] = str(third_term_score)
                else:
                    row_data[5] = ""  # Leave the cell blank if score is not above zero


                # Calculate the average score across all terms
                term_scores = [score for score in scores.values() if isinstance(score, Decimal)]
                if term_scores:
                    # average_score = sum(term_scores) / len(term_scores)
                    average_score = sum(term_scores) / 3
                    average_score = round(average_score, 2)
                    row_data[6] = str(average_score)

                    if average_score >= 90:
                        row_data[7] = 'A1'
                    elif average_score >= 80:
                        row_data[7] = 'B2'
                    elif average_score >= 75:
                        row_data[7] = 'B3'
                    elif average_score >= 70:
                        row_data[7] = 'C4'
                    elif average_score >= 65:
                        row_data[7] = 'C5'
                    elif average_score >= 60:
                        row_data[7] = 'C6'
                    elif average_score >= 50:
                        row_data[7] = 'P'
                    elif average_score < 50:
                        row_data[7] = 'F'
                    else:
                        row_data[7] = 'NG'

            # Append the row data to the table data
            data.append(row_data)

        # Calculate positions based on average scores
        sorted_students = sorted(data[1:], key=lambda x: float(x[6]), reverse=True)
        for index, student_data in enumerate(sorted_students, start=1):
            student_data[-1] = str(index)

        # Append positions to the last row of the table
        data.append(row_data[8])

        # Build the table
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),
            ('BOX', (0, 0), (-1, -1), 0.25, colors.black),
        ]))

        # Add the table to the elements
        elements.append(table)

        # Get the total number of students
        total_students = len(students)
        # Create a paragraph for the total number of students
        total_students_paragraph = Paragraph(f"<b>Total Number of Students: {total_students}</b>", custom_text_style)
        elements.append(total_students_paragraph)

        # Extract average scores
        average_scores = [float(student_data[6]) for student_data in sorted_students]

        # Find highest and lowest averages
        highest_average = max(average_scores)
        lowest_average = min(average_scores)

        highest_paragraph = Paragraph(f"<b>Highest Average in Class: {highest_average}</b>", custom_text_style)
        elements.append(highest_paragraph)

        lowest_paragraph = Paragraph(f"<b>Lowest Average in Class: {lowest_average}</b>", custom_text_style)
        elements.append(lowest_paragraph)

        class_average = sum(float(row[6]) for row in data[1:] if len(row) >= 7) / total_students

        class_average = round(class_average, 2)
        class_average_paragraph = Paragraph(f"<b>Class Average: {class_average}</b>", custom_text_style)
        elements.append(class_average_paragraph)
        # Build the document with elements
        doc.build(elements)

        # Get PDF content from buffer
        pdf_data = buffer.getvalue()
        buffer.close()

        # Return PDF as HTTP response
        response = HttpResponse(pdf_data, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="Cumulative_{subject.title}_Result.pdf"'
        return response


def generate_cumulative_broad_sheet_pdf(request, pk):
    program = get_object_or_404(Program, pk=pk)
    current_session = Session.objects.get(is_current_session=True)
    current_term = Term.objects.get(is_current_term=True)

    # Get all subjects associated with the program
    subjects = Subject.objects.filter(program=program, term=current_term)
    students = Student.objects.filter(student__department=program)


    # Create the PDF object using the buffer
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), rightMargin=10, leftMargin=10, topMargin=7, bottomMargin=7)

    # Define frames
    border_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal', showBoundary=1)
    content_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')

    # Add page template
    template = PageTemplate(id='border', frames=[border_frame])
    doc.addPageTemplates([template, PageTemplate(id='content', frames=[content_frame])])

    # Styles
    styles = getSampleStyleSheet()
    custom_text_style = styles['Normal']
    custom_text_style_first_line = styles['Heading1']

    # Custom text
    custom_text = [
        "NUURUL HUDA ISLAMIC SCHOOLS",
        "Motto: LIGHT & GUIDANCE",
        "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
        f"<b>CUMULATIVE BROAD SHEET OF {current_session} ACADEMIC SESSION FOR {program.title.upper()}</b>",
    ]

    # Create custom text paragraphs
    custom_text_paragraphs = [Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style) for text in custom_text]

    # Create a container for the logo and text
    logo_and_text = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=90, height=55)

    new = ''
    # Combine elements into a table
    combined_table = Table([[new, logo_and_text, custom_text_paragraphs]], colWidths=[1.0 * doc.width / 12, 2.2 * doc.width / 12, 8.8 * doc.width / 12])
    combined_table.setStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ])

    # Add elements to the document
    elements = [combined_table]

    students_in_department = Student.objects.filter(student__department=program)

    # Create a dictionary to store the average scores of each student in each subject across all terms
    student_subject_averages = {}

    # Loop through all students in the department
    for student_in_department in students_in_department:
        student_id = student_in_department.student.id

        # Get all subjects taken by the current student across all terms
        taken_subjects = TakenSubject.objects.filter(student__student__id=student_id)

        # Create a dictionary to store the average scores of each subject for the current student
        subject_averages = {}

        # Loop through all subjects taken by the current student
        for subject in taken_subjects:
            subject_title = subject.subject.title

            # Get all scores of the current subject for the current student across all terms
            scores = TakenSubject.objects.filter(
                student__student__id=student_id,
                subject__title=subject_title,
                total__gt=0  # Exclude scores of zero
            ).values_list('total', flat=True)

            # Calculate the average score for the current subject
            if scores:
                # average_score = sum(scores) / len(scores)
                average_score = sum(scores) / 3
                subject_averages[subject_title] = round(average_score, 2)

        # Add the subject averages for the current student to the dictionary
        student_subject_averages[student_id] = subject_averages
    # Add a space before the table
    elements.append(Spacer(1, 20))

    header = ["S/N\n", "Admin No\n", "Full Name\n"] + [subject.title for subject in subjects] + ["No. of Sub", "Ave", "POS", "Status"]

    data = [header]

    # Calculate the average score for each student
    student_average = {}  # Dictionary to store each student's average score
    for student in students:
        total_score = sum(student_subject_averages.get(student.student.id, {}).values())
        num_subjects = len(student_subject_averages.get(student.student.id, {}))
        if num_subjects > 0:
            student_average[student.student.id] = total_score / num_subjects
        else:
            student_average[student.student.id] = 0

    # Sort the students based on their average scores
    sorted_students = sorted(students, key=lambda student: student_average.get(student.student.id, 0), reverse=True)

    # Assign positions to the sorted students
    positions = {}  # Dictionary to store each student's position
    for position, student in enumerate(sorted_students, start=1):
        positions[student.student.id] = position


    # Iterate through each student in the table
    for index, student in enumerate(students, start=1):
        student_id = student.student.id  # Get the student's ID
        full_name = student.student.get_full_name  # Get the student's full name
        row_data = [str(index), student.student.username, full_name]  # Initialize row data with ID, username, and full name

        # Get the number of subjects for the current student
        num_subjects = len(student_subject_averages.get(student_id, {}))

        # Initialize total score for the student
        total_score = 0

        # Loop through each subject
        for subject in subjects:
            subject_title = subject.title  # Get the title of the subject

            # Check if the student's average for the subject exists in the dictionary
            if student_subject_averages.get(student_id) and student_subject_averages[student_id].get(subject_title):
                # If the average exists, append it to the row data
                subject_average = student_subject_averages[student_id][subject_title]
                row_data.append(subject_average)
                total_score += subject_average  # Add the subject average to the total score
            else:
                # If the average doesn't exist, append an empty string
                row_data.append("0")

        # Calculate the average score for the student
        if num_subjects > 0:
            student_average = total_score / num_subjects
        else:
            student_average = 0

        # Append the number of subjects to the row data
        row_data.append(str(num_subjects))
        # Append the student's average score to the row data
        row_data.append(round(student_average, 2))
         # Get the student's position from the positions dictionary
        student_position = positions.get(student_id)

        # Append the student's position to the row data
        row_data.append(str(student_position))

        # Check if the student's average is above 50
        if student_average >= 50:
            row_data.append("PROM\nOTED")
        else:
            row_data.append("REPEAT")

        data.append(row_data)


    # Get the sample stylesheet
    styles = getSampleStyleSheet()
    normal_style = styles['Normal']

    # Create the table
    table = Table(data, repeatRows=1)

    # Define table style
    table_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),  # Header background color
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),  # Header text color
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),  # Center align all cells
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),  # Add inner grid lines
        ('BOX', (0, 0), (-1, -1), 0.25, colors.black),
    ]

    # Apply table style
    table.setStyle(TableStyle(table_style))

    # Add table to the elements
    elements.append(table)

    # Create the table using the data
    table = Table(data)
    all_subjects = set()
    for student_averages in student_subject_averages.values():
        all_subjects.update(student_averages.keys())

    # Initialize dictionaries to store highest and lowest averages for each subject
    highest_averages = {}
    lowest_averages = {}
    subject_avg_of_avgs = {}

    # Calculate highest and lowest averages for each subject
    for subject in all_subjects:
        total_avg_sum = 0
        count = 0
        highest_average = float('-inf')
        lowest_average = float('inf')

        for student_averages in student_subject_averages.values():
            if subject in student_averages:
                total_avg_sum += student_averages[subject]
                count += 1

        if count > 0:
            subject_avg_of_avgs[subject] = round(total_avg_sum / count, 2)
        else:
            subject_avg_of_avgs[subject] = 0

        for std, averages in student_subject_averages.items():
            if subject in averages:
                average = averages[subject]
                if average > highest_average:
                    highest_average = average
                if average < lowest_average:
                    lowest_average = average
        highest_averages[subject] = highest_average
        lowest_averages[subject] = lowest_average

    total_subject_avg = 0
    total_subject_count = len(subject_avg_of_avgs)

    # Iterate through each subject average and add it to the total
    for subject, avg in subject_avg_of_avgs.items():
        total_subject_avg += avg

    # Calculate the average of all averages
    average_of_all_averages = total_subject_avg / total_subject_count

    # # Round the average to two decimal places
    average_of_all_averages = round(average_of_all_averages, 2)

    # Get the total number of students
    total_students = len(students)
    # Create a paragraph for the total number of students
    total_students_paragraph = Paragraph(f"Total Number of Students: {total_students}", custom_text_style)

    # Add total students paragraph to the elements
    elements.append(total_students_paragraph)

    # Calculate the total number of promoted students
    total_promoted_students = sum(1 for student_data in data[1:] if float(student_data[-3]) >= 50)
    total_repeated_students = sum(1 for student_data in data[1:] if float(student_data[-3]) < 50)

    # Create a paragraph for the total number of promoted students
    total_promoted_students_paragraph = Paragraph(f"Total Promoted Students: {total_promoted_students}", custom_text_style)

    # Create a paragraph for the total number of repeated students
    total_repeated_students_paragraph = Paragraph(f"Total Repeated Students: {total_repeated_students}", custom_text_style)

    # Add total promoted students paragraph to the elements
    elements.append(total_promoted_students_paragraph)

    # Add total repeated students paragraph to the elements
    elements.append(total_repeated_students_paragraph)

    # Create a paragraph for the class average
    class_average_paragraph = Paragraph(f"Class Average: {average_of_all_averages}", custom_text_style)

    # Add class average paragraph to the elements
    elements.append(class_average_paragraph)

    # Initialize variables to store the highest and lowest averages
    highest_average = None
    lowest_average = None

    # Iterate through the data to find the highest and lowest averages
    for student_data in data[1:]:  # Exclude the header row
        average = float(student_data[-3])  # Get the average score
        if highest_average is None or average > highest_average:
            highest_average = average
        if lowest_average is None or average < lowest_average:
            lowest_average = average

    # Create paragraphs for the highest and lowest averages
    highest_average_paragraph = Paragraph(f"Highest Average: {round(highest_average, 2)}", custom_text_style)
    lowest_average_paragraph = Paragraph(f"Lowest Average: {round(lowest_average, 2)}", custom_text_style)

    # Add highest and lowest average paragraphs to the elements
    elements.extend([highest_average_paragraph, lowest_average_paragraph])

    # Build the document with elements
    doc.build(elements)

    # Get PDF content from buffer
    pdf_data = buffer.getvalue()
    buffer.close()

    # Write PDF content to response
    response = HttpResponse(pdf_data, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Cumulative Broad Sheet for {program.title}.pdf"'

    return response


def generate_broad_sheet_pdf(request, pk):
    program = get_object_or_404(Program, pk=pk)
    current_session = Session.objects.get(is_current_session=True)
    current_term = Term.objects.get(is_current_term=True)

    # Get all subjects associated with the program
    subjects = Subject.objects.filter(program=program, term=current_term)
    students = Student.objects.filter(student__department=program)


    # Create the PDF object using the buffer
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), rightMargin=10, leftMargin=10, topMargin=7, bottomMargin=7)

    # Define frames
    border_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal', showBoundary=1)
    content_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')

    # Add page template
    template = PageTemplate(id='border', frames=[border_frame])
    doc.addPageTemplates([template, PageTemplate(id='content', frames=[content_frame])])

    # Styles
    styles = getSampleStyleSheet()
    custom_text_style = styles['Normal']
    custom_text_style_first_line = styles['Heading1']

    # Custom text
    custom_text = [
        "NUURUL HUDA ISLAMIC SCHOOLS",
        "Motto: LIGHT & GUIDANCE",
        "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
        f"<b>BROAD SHEET RESULT OF {program.title.upper()} FOR {current_term.term.upper()} TERM {current_session} ACADEMIC SESSION</b>",
    ]

    # Create custom text paragraphs
    custom_text_paragraphs = [Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style) for text in custom_text]

    # Create a container for the logo and text
    logo_and_text = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=90, height=55)

    new = ''
    # Combine elements into a table
    combined_table = Table([[new, logo_and_text, custom_text_paragraphs]], colWidths=[1.0 * doc.width / 12, 2.2 * doc.width / 12, 8.8 * doc.width / 12])
    combined_table.setStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ])

    # Add elements to the document
    elements = [combined_table]

    students_in_department = Student.objects.filter(student__department=program)

    # Create a dictionary to store the average scores of each student in each subject of the current terms
    student_subject_averages = {}

    # Loop through all students in the department
    for student_in_department in students_in_department:
        student_id = student_in_department.student.id

        # Get all subjects taken by the current student of the current terms
        taken_subjects = TakenSubject.objects.filter(student__student__id=student_id, subject__term=current_term)

        # Create a dictionary to store the average scores of each subject for the current student
        subject_averages = {}

        # Loop through all subjects taken by the current student
        for subject in taken_subjects:
            subject_title = subject.subject.title

            # Get all scores of the current subject for the current student of the current terms
            scores = TakenSubject.objects.filter(
                student__student__id=student_id,
                subject__title=subject_title,
                subject__term = current_term,
                total__gt=0  # Exclude scores of zero
            ).values_list('total', flat=True)

            # Calculate the average score for the current subject
            if scores:
                average_score = sum(scores) / len(scores)
                subject_averages[subject_title] = round(average_score, 2)

        # Add the subject averages for the current student to the dictionary
        student_subject_averages[student_id] = subject_averages

    # Add a space before the table
    elements.append(Spacer(1, 20))

    header = ["S/N\n", "Admin No\n", "Full Name\n"] + [subject.title for subject in subjects] + ["No. of Sub", "Total", "Ave", "POS"]

    data = [header]

    # Calculate the average score for each student
    student_average = {}  # Dictionary to store each student's average score
    for student in students:
        total_score = sum(student_subject_averages.get(student.student.id, {}).values())
        num_subjects = len(student_subject_averages.get(student.student.id, {}))
        if num_subjects > 0:
            student_average[student.student.id] = total_score / num_subjects
        else:
            student_average[student.student.id] = 0

    # Sort the students based on their average scores
    sorted_students = sorted(students, key=lambda student: student_average.get(student.student.id, 0), reverse=True)

    # Assign positions to the sorted students
    positions = {}  # Dictionary to store each student's position
    for position, student in enumerate(sorted_students, start=1):
        positions[student.student.id] = position

    # Iterate through each student in the table
    for index, student in enumerate(students, start=1):
        student_id = student.student.id  # Get the student's ID
        username = student.student.username
        full_name = student.student.get_full_name  # Get the student's full name


        row_data = [str(index), username, full_name]  # Initialize row data with ID, username, and full name

        # Get the number of subjects for the current student
        num_subjects = len(student_subject_averages.get(student_id, {}))

        # Initialize total score for the student
        total_score = 0

        # Loop through each subject
        for subject in subjects:
            subject_title = subject.title  # Get the title of the subject

            # Check if the student's average for the subject exists in the dictionary
            if student_subject_averages.get(student_id) and student_subject_averages[student_id].get(subject_title):
                # If the average exists, append it to the row data
                subject_average = student_subject_averages[student_id][subject_title]
                row_data.append(subject_average)
                total_score += subject_average  # Add the subject average to the total score
            else:
                # If the average doesn't exist, append an empty string
                row_data.append("0")

        # Calculate the average score for the student
        if num_subjects > 0:
            student_average = total_score / num_subjects
        else:
            student_average = 0

        # Append the number of subjects to the row data
        row_data.append(str(num_subjects))
        # Append the student's total score to the row data
        row_data.append(round(total_score))
        # Append the student's average score to the row data
        row_data.append(round(student_average, 2))
         # Get the student's position from the positions dictionary
        student_position = positions.get(student_id)

        # Append the student's position to the row data
        row_data.append(str(student_position))

        data.append(row_data)


    # Get the sample stylesheet
    styles = getSampleStyleSheet()
    normal_style = styles['Normal']


    # Create the table
    table = Table(data, repeatRows=1)

    # Define table style
    table_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),  # Header background color
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),  # Header text color
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),  # Center align all cells
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),  # Add inner grid lines
        ('BOX', (0, 0), (-1, -1), 0.25, colors.black),  # Add outer border
    ]

    # Apply table style
    table.setStyle(TableStyle(table_style))

    # Add table to the elements
    elements.append(table)

    # Create the table using the data
    table = Table(data)
    all_subjects = set()
    for student_averages in student_subject_averages.values():
        all_subjects.update(student_averages.keys())

    # Initialize dictionaries to store highest and lowest averages for each subject
    highest_averages = {}
    lowest_averages = {}
    subject_avg_of_avgs = {}

    # Calculate highest and lowest averages for each subject
    for subject in all_subjects:
        total_avg_sum = 0
        count = 0
        highest_average = float('-inf')
        lowest_average = float('inf')

        for student_averages in student_subject_averages.values():
            if subject in student_averages:
                total_avg_sum += student_averages[subject]
                count += 1

        if count > 0:
            subject_avg_of_avgs[subject] = round(total_avg_sum / count, 2)
        else:
            subject_avg_of_avgs[subject] = 0

        for std, averages in student_subject_averages.items():
            if subject in averages:
                average = averages[subject]
                if average > highest_average:
                    highest_average = average
                if average < lowest_average:
                    lowest_average = average
        highest_averages[subject] = highest_average
        lowest_averages[subject] = lowest_average

    total_subject_avg = 0
    total_subject_count = len(subject_avg_of_avgs)

    # Iterate through each subject average and add it to the total
    for subject, avg in subject_avg_of_avgs.items():
        total_subject_avg += avg

    # Calculate the average of all averages
    average_of_all_averages = total_subject_avg / total_subject_count

    # # Round the average to two decimal places
    average_of_all_averages = round(average_of_all_averages, 2)

    # Get the total number of students
    total_students = len(students)
    # Create a paragraph for the total number of students
    total_students_paragraph = Paragraph(f"Total Number of Students: {total_students}", custom_text_style)

    # Add total students paragraph to the elements
    elements.append(total_students_paragraph)

    # Create a paragraph for the class average
    class_average_paragraph = Paragraph(f"Class Average: {average_of_all_averages}", custom_text_style)

    # Add class average paragraph to the elements
    elements.append(class_average_paragraph)

    # Initialize variables to store the highest and lowest averages
    highest_average = None
    lowest_average = None

    # Iterate through the data to find the highest and lowest averages
    for student_data in data[1:]:  # Exclude the header row
        average = float(student_data[-2])  # Get the average score
        if highest_average is None or average > highest_average:
            highest_average = average
        if lowest_average is None or average < lowest_average:
            lowest_average = average

    # Create paragraphs for the highest and lowest averages
    highest_average_paragraph = Paragraph(f"Highest Average: {round(highest_average, 2)}", custom_text_style)
    lowest_average_paragraph = Paragraph(f"Lowest Average: {round(lowest_average, 2)}", custom_text_style)

    # Add highest and lowest average paragraphs to the elements
    elements.extend([highest_average_paragraph, lowest_average_paragraph])

    # Build the document with elements
    doc.build(elements)

    # Get PDF content from buffer
    pdf_data = buffer.getvalue()
    buffer.close()

    # Write PDF content to response
    response = HttpResponse(pdf_data, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Broad Sheet for {program.title}.pdf"'

    return response



def email_result(student_id):
    current_term = Term.objects.get(is_current_term=True)
    current_session = Session.objects.get(is_current_session=True)

    student = get_object_or_404(Student, id=student_id)
    taken_subjects = TakenSubject.objects.filter(
        student__student__id=student.student.id,
        subject__term=current_term,
        total__isnull=False,
        total__gt=0  # Assuming scores are greater than zero
    )

    class_teacher = None
    if student.student.department:
        try:
            class_teacher = ClassTeacher.objects.get(department=student.student.department)
        except ClassTeacher.DoesNotExist:
            pass

    # Create a file-like buffer to receive PDF data.
    buffer = BytesIO()

    # Create the PDF object using the buffer.
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=10, leftMargin=10, topMargin=7, bottomMargin=7)

    border_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal', showBoundary=1)

    # Customize the border style
    border_frame.bottomPadding = 0.5 * inch
    border_frame.borderColor = colors.blue  # Set border color to blue
    border_frame.borderWidth = 2  # Border width

    template = PageTemplate(id='border', frames=[border_frame])
    doc.addPageTemplates([template])


    styles = getSampleStyleSheet()

    elements = []

    custom_text = [
        "NUURUL HUDA ISLAMIC SCHOOLS",
        "Motto: LIGHT & GUIDANCE",
        "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
    ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Heading1']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    # Create a container for the logo and text
    logo_and_text = []


    logo = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=90, height=55)
    logo_and_text.append(logo)

    logo_and_text1 = []
    student_picture_path = student.student.picture.path
    pic = Image(student_picture_path, width=70, height=70)

    logo_and_text1.append(pic)

    combined_table = Table([[logo_and_text, custom_text_paragraphs, logo_and_text1]], colWidths=[2.2 * doc.width / 12, 7.8 * doc.width / 12, 2 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)

    total_score_sum = 0
    for subject in taken_subjects:
        subject_data = [
            subject.subject.title,
            subject.c_a,
            subject.exam,
            subject.total,
            subject.grade,
            subject.comment,
            subject.subject.taken_subjects.aggregate(Min('total'))['total__min'],
            subject.subject.taken_subjects.aggregate(Max('total'))['total__max'],
            round(subject.subject.taken_subjects.aggregate(Avg('total'))['total__avg'], 2),
            subject.subject.taken_subjects.filter(total__gt=0).count(),  # This is the count of students with scores greater than zero
            subject.position,
        ]
        total_score_sum += subject.total

    # Calculate class statistics based on subjects with scores
    students_in_department = Student.objects.filter(student__department=student.student.department)
    total_score_sum1 = 0
    lowest_in_class = float('inf')
    highest_in_class = float('-inf')

    for student_in_dept in students_in_department:
        student_subjects = TakenSubject.objects.filter(student=student_in_dept, subject__term=current_term, total__isnull=False, total__gt=0)

        student_total_average = student_subjects.aggregate(Avg('total'))['total__avg']

        if student_total_average is not None:
            total_score_sum1 += student_total_average

        if student_total_average is not None:
            lowest_in_class = min(lowest_in_class, student_total_average)

        if student_total_average is not None:
            highest_in_class = max(highest_in_class, student_total_average)

    class_average = total_score_sum1 / students_in_department.count() if students_in_department.count() > 0 else 0

    total_score_sum = total_score_sum

    student_total_average = total_score_sum / len(taken_subjects) if len(taken_subjects) > 0 else 0

    next_term_begins = current_term.next_term_begins

    custom_text = [
        'Name: ' + student.student.get_full_name.upper(),
        'Admission No.: ' + student.student.username,
        'Term: ' + str(current_term) + ' Term',
    ]

    custom_text1 = [
        'Session: ' + str(current_session),
        'Class: ' + str(student.student.department),
        f"Total Score: {total_score_sum:.2f}",
    ]

    final_average_subject = TakenSubject(total=student_total_average)

    # Get the grade for the final average using the get_grade function in TakenSubject
    final_average_grade = final_average_subject.get_grade(student_total_average)

    custom_text2 = [
        f"Class Average: {class_average:.2f}",
        f"Highest in Class: {highest_in_class:.2f}",
        f"Lowest in Class: {lowest_in_class:.2f}",
        ]

    custom_text3 = [
        f"Final Ave: {student_total_average:.2f}",
        f"Final Grade: {final_average_grade}",
        f"Days Absent: {student.days_absent}",
        ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Normal']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    custom_text_paragraphs1 = []
    for text in custom_text1:
        custom_text_paragraph1 = Paragraph(text, custom_text_style_first_line if text == custom_text1[0] else custom_text_style)
        custom_text_paragraphs1.append(custom_text_paragraph1)

    custom_text_paragraphs2 = []
    for text in custom_text2:
        custom_text_paragraph2 = Paragraph(text, custom_text_style_first_line if text == custom_text2[0] else custom_text_style)
        custom_text_paragraphs2.append(custom_text_paragraph2)

    custom_text_paragraphs3 = []
    for text in custom_text3:
        custom_text_paragraph3 = Paragraph(text, custom_text_style_first_line if text == custom_text3[0] else custom_text_style)
        custom_text_paragraphs3.append(custom_text_paragraph3)

    logo_and_text = []

    student_picture_path = student.student.picture.path

    logo = Image(student_picture_path, width=70, height=70)
    logo_and_text.append(logo)

    combined_table = Table([[custom_text_paragraphs, custom_text_paragraphs1, custom_text_paragraphs2, custom_text_paragraphs3]], colWidths=[5 * doc.width / 12, 2.5 * doc.width / 12, 2.5 * doc.width / 12, 2 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)


    # Create a table for subject results based on subjects with scores
    data = [['Subject', 'C_A', 'Exam', 'Total', 'GRD', 'Lowest Score', 'Highest Score', 'Class Average','POS', 'Out of',  'Comment']]
    total_score_sum = 0
    for subject in taken_subjects:
        subject_data = [
            subject.subject.title,
            subject.c_a,
            subject.exam,
            subject.total,
            subject.grade,
            subject.subject.taken_subjects.aggregate(Min('total'))['total__min'],
            subject.subject.taken_subjects.aggregate(Max('total'))['total__max'],
            round(subject.subject.taken_subjects.aggregate(Avg('total'))['total__avg'], 2),
            subject.position,
            subject.subject.taken_subjects.filter(total__gt=0).count(),  # This is the count of students with scores greater than zero
            subject.comment,
        ]
        total_score_sum += subject.total
        data.append(subject_data)

    # Create a custom style for the "Lowest Score" header cell with two lines of text
    custom_style = ParagraphStyle(name="CustomHeaderStyle", alignment=1)  # Center alignment
    custom_style.leading = 8
    custom_style.textColor = colors.green

    # Create the "Lowest Score" header cell with two lines of text
    lowest_score_header = Paragraph("Low<br />in<br />Class", custom_style)
    highest_score_header = Paragraph("High<br />in<br />Class", custom_style)
    class_ave = Paragraph("Class<br />Ave", custom_style)

    # Add the custom header cell to the table data
    data[0][5] = lowest_score_header
    data[0][6] = highest_score_header
    data[0][7] = class_ave

    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.white),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ])
    )

    header_style = [
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.green),  # White text color for the header row
    ]

    subject_column_style = [
        ('TEXTCOLOR', (0, 0), (0, -1), colors.green),  # White text color for the subject column
    ]

    # Apply the styles to the table
    table.setStyle(TableStyle(header_style))  # Apply header style to the header row
    table.setStyle(TableStyle(subject_column_style, colWidths=[1.5 * inch]))  # Apply subject column style

    elements.append(table)

    # Create a custom table to split the first line of text into two parts
    first_line_table = Table([
        [Paragraph("GRADE DETAILS:", styles['Normal']), None, Paragraph("Total No. of Students: " + str(students_in_department.count()), styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])

    # Add the custom table to the elements list
    elements.append(first_line_table)

    # Add the second line of text
    elements.append(Paragraph("[A1 = 90-100, B2 = 80-89, B3 = 75-79, C4 = 70-74, C5 = 65-69, C6 = 60-64, P = 50-59, F9 = 0-49]", styles['Normal']))

    elements.append(Paragraph("SCALE", styles['Heading4']))
    table1 = Table([
        [Paragraph("5 - Excellence Degree of Observable Trait", styles['Normal']), None, Paragraph("4 - Good Level of Observable Trait", styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])
    table2 = Table([
        [Paragraph("3 - Fair But Acceptable Level of Observable Trait", styles['Normal']), None, Paragraph("2 - Poor Level of Observable Trait", styles['Normal'])]
    ], colWidths=[6 * doc.width / 12, 1 * doc.width / 12, 5 * doc.width / 12])

    elements.append(table1)
    elements.append(table2)
    elements.append(Paragraph("1 - No Observable Trait", styles['Normal']))
    elements.append(Spacer(1,6))

    if class_teacher:
        elements.append(Paragraph("CLASS TEACHER: " + class_teacher.teacher.get_full_name, styles['Normal']))
    else:
        elements.append(Paragraph("CLASS TEACHER: ", styles['Normal']))

    if student.comments:
        elements.append(Paragraph("CLASS TEACHER'S COMMENT: " + student.comments, styles['Normal']))
    else:
        elements.append(Paragraph("CLASS TEACHER'S COMMENT: ", styles['Normal']))

    fourth_table_data = [
        ["HEAD TEACHER'S SIGN", Image('/home/teymcdgk/NHIS/static/img/head_teacher.png')],
    ]
    fifth_table_data = [
        ["NEXT TERM BEGINS: " + str(next_term_begins.strftime("%d, %B %Y"))],
    ]

    fourth_table = Table(fourth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    fifth_table = Table(fifth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    section2 = [fifth_table, fourth_table]
    elements.append(Table([section2], colWidths=[4 * inch, 4 * inch]))

    doc.build(elements)

    # Create a copy of the buffer before it's closed
    buffer_copy = BytesIO(buffer.getvalue())
    # Rewind the buffer.
    buffer.seek(0)

    # Set up the response to the browser.
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{student.student.get_full_name} {current_term} Term {current_session} Session Result.pdf"'

    return buffer_copy.getvalue()

def email_cummulative_result(student_id):
    student = get_object_or_404(Student, id=student_id)
    current_session = Session.objects.get(is_current_session=True)
    terms = Term.objects.filter(session=current_session)
    current_term = Term.objects.get(is_current_term=True)

    class_teacher = None
    if student.student.department:
        try:
            class_teacher = ClassTeacher.objects.get(department=student.student.department)
        except ClassTeacher.DoesNotExist:
            pass

    # Create the PDF object using the buffer
    buffer = BytesIO()

    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=10, leftMargin=10, topMargin=7, bottomMargin=7)
    border_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal', showBoundary=1)

    border_frame.bottomPadding = 0.5 * inch
    border_frame.borderColor = colors.blue
    border_frame.borderWidth = 2

    template = PageTemplate(id='border', frames=[border_frame])
    doc.addPageTemplates([template])
    # Define a frame for the content
    content_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')
    doc.addPageTemplates([PageTemplate(id='content', frames=[content_frame])])

    styles = getSampleStyleSheet()

    elements = []

    custom_text = [
        "NUURUL HUDA ISLAMIC SCHOOLS",
        "Motto: LIGHT & GUIDANCE",
        "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
        '<b>CUMULATIVE REPORT SHEET FOR ' + str(current_session) + ' ACADEMIC SESSION</b>',
    ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Heading1']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    # Create a container for the logo and text
    logo_and_text = []


    logo = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=90, height=55)
    logo_and_text.append(logo)

    logo_and_text1 = []
    student_picture_path = student.student.picture.path
    pic = Image(student_picture_path, width=70, height=70)
    logo_and_text1.append(pic)

    combined_table = Table([[logo_and_text, custom_text_paragraphs, logo_and_text1]], colWidths=[2.2 * doc.width / 12, 7.8 * doc.width / 12, 2 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)

    custom_text = [
        'Name: ' + student.student.get_full_name.upper(),
        'Admission No.: ' + student.student.username,
        'Term: ' + str(current_term) + ' Term',
    ]

    custom_text1 = [
        'Session: ' + str(current_session),
        'Class: ' + str(student.student.department),
        "No. in Class: ",
    ]

    custom_text2 = [
        "Class Average: ",
        "Highest in Class: ",
        "Lowest in Class: ",
        ]

    custom_text3 = [
        "Final Ave: ",
        "Final Grade: ",
        "Days Absent: " + str(student.days_absent),
        ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Normal']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    custom_text_paragraphs1 = []
    for text in custom_text1:
        custom_text_paragraph1 = Paragraph(text, custom_text_style_first_line if text == custom_text1[0] else custom_text_style)
        custom_text_paragraphs1.append(custom_text_paragraph1)


    custom_text_paragraphs3 = []
    for text in custom_text3:
        custom_text_paragraph3 = Paragraph(text, custom_text_style_first_line if text == custom_text3[0] else custom_text_style)
        custom_text_paragraphs3.append(custom_text_paragraph3)

    combined_table = Table([[custom_text_paragraphs, custom_text_paragraphs1, custom_text_paragraphs3]], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 3.5 * doc.width / 12, 1.5 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    taken_subjects = TakenSubject.objects.filter(
            student__student__id=student.student.id,
            subject__term=current_term
        ).exclude(c_a=0, exam=0, total=0)

    cumulative_result_data = [
        ["Subject", "CA", "Exam", "Total", "1st", "2nd", "Ave", "GRD", "POS", "Out of", "Low", "High", "C Ave", "Comm"]
    ]

    # Create a custom style for the "Lowest Score" header cell with two lines of text
    custom_style = ParagraphStyle(name="CustomHeaderStyle", alignment=1)  # Center alignment
    custom_style.leading = 8
    custom_style.textColor = colors.white

    # Create the "Lowest Score" header cell with two lines of text
    lowest_score_header = Paragraph("Low<br />in<br />Class", custom_style)
    highest_score_header = Paragraph("High<br />in<br />Class", custom_style)
    class_ave = Paragraph("Class<br />Ave", custom_style)
    first_term = Paragraph("1ST<br /> <br /> Term", custom_style)
    second_term = Paragraph("2ND<br /> <br /> Term", custom_style)
    comment = Paragraph("Comment", custom_style)
    out_of = Paragraph("Out<br /> <br />  of", custom_style)

    # Add the custom header cell to the table data
    cumulative_result_data[0][4] = first_term
    cumulative_result_data[0][5] = second_term
    cumulative_result_data[0][9] = out_of
    cumulative_result_data[0][10] = lowest_score_header
    cumulative_result_data[0][11] = highest_score_header
    cumulative_result_data[0][12] = class_ave
    cumulative_result_data[0][13] = comment

    # Create a dictionary to store subject data for all terms
    subject_data = {}
    total_subject_averages = 0
    subject_count = 0
    # Loop through the subjects of the current term (3rd term)
    for subject in taken_subjects:
        subject_title = subject.subject.title

        # Initialize subject data with zeros
        subject_data[subject_title] = {
            "Subject": subject_title,
            "CA": 0,
            "Exam": 0,
            "Total": 0,
            "1st Term": 0,
            "2nd Term": 0,
        }

    # Loop through the terms to collect data for each subject
    for term in terms:
        term_title = str(term)

        # Get all subjects for the current term
        subjects_in_term = TakenSubject.objects.filter(
            student__student__id=student.student.id,
            subject__term=term
        ).exclude(c_a=0, exam=0, total=0)

        # Update the subject data with scores for the current term
        for subject in subjects_in_term:
            subject_title = subject.subject.title
            if subject_title in subject_data:
                subject_data[subject_title]["CA"] = subject.c_a
                subject_data[subject_title]["Exam"] = subject.exam
                subject_data[subject_title]["Total"] = subject.total

                # Calculate the 1st Term and 2nd Term Totals
                if term_title == "First":
                    subject_data[subject_title]["1st Term"] = subject.total
                elif term_title == "Second":
                    subject_data[subject_title]["2nd Term"] = subject.total

    students_in_department = Student.objects.filter(student__department=student.student.department)

    # Create a dictionary to store the average scores of each student in each subject across all terms
    student_subject_averages = {}

    # Loop through all students in the department
    for student_in_department in students_in_department:
        student_name = student_in_department.student

        # Get all subjects taken by the current student across all terms
        taken_subjects = TakenSubject.objects.filter(student__student__id=student_in_department.student.id)

        # Create a dictionary to store the average scores of each subject for the current student
        subject_averages = {}

        # Loop through all subjects taken by the current student
        for subject in taken_subjects:
            subject_title = subject.subject.title

            # Get all scores of the current subject for the current student across all terms
            scores = TakenSubject.objects.filter(
                student__student__id=student_in_department.student.id,
                subject__title=subject_title,
                total__gt=0  # Exclude scores of zero
            ).values_list('total', flat=True)

            # Calculate the average score for the current subject
            if scores:
                average_score = sum(scores) / len(scores)
                subject_averages[subject_title] = round(average_score, 2)

        # Add the subject averages for the current student to the dictionary
        student_subject_averages[student_name] = subject_averages

    # Create a dictionary to store the average of averages for each student
    average_of_averages = {}

    # Iterate through each student in the department
    for std, subject_averages in student_subject_averages.items():
        # Calculate the average of the averages for the current student
        total_avg_sum = sum(subject_averages.values())
        count = len(subject_averages)
        avg_of_avg = total_avg_sum / count if count > 0 else 0

        # Store the result in the dictionary
        average_of_averages[std] = round(avg_of_avg, 2)

    # Initialize variables to store the highest and lowest averages
    highest_average_in_class = float('-inf')
    lowest_average_in_class = float('inf')

    # Iterate through each student in the average_of_averages dictionary
    for std, avg in average_of_averages.items():
        # Check if the current average is higher than the current highest average
        if avg > highest_average_in_class:
            highest_average_in_class = avg

        # Check if the current average is lower than the current lowest average
        if avg < lowest_average_in_class:
            lowest_average_in_class = avg


    all_subjects = set()
    for student_averages in student_subject_averages.values():
        all_subjects.update(student_averages.keys())

    # Initialize dictionaries to store highest and lowest averages for each subject
    highest_averages = {}
    lowest_averages = {}
    subject_avg_of_avgs = {}

    # Calculate highest and lowest averages for each subject
    for subject in all_subjects:
        total_avg_sum = 0
        count = 0
        highest_average = float('-inf')
        lowest_average = float('inf')

        for student_averages in student_subject_averages.values():
            if subject in student_averages:
                total_avg_sum += student_averages[subject]
                count += 1

        if count > 0:
            subject_avg_of_avgs[subject] = round(total_avg_sum / count, 2)
        else:
            subject_avg_of_avgs[subject] = 0

        for std, averages in student_subject_averages.items():
            if subject in averages:
                average = averages[subject]
                if average > highest_average:
                    highest_average = average
                if average < lowest_average:
                    lowest_average = average
        highest_averages[subject] = highest_average
        lowest_averages[subject] = lowest_average

    # Calculate the Average, Lowest, and Highest Scores
    for subject_title, data in subject_data.items():
        # Calculate the average score across all terms
        total_scores = [data["Total"], data["1st Term"], data["2nd Term"]]
        total_scores = [score for score in total_scores if score != 0]
        average_score = sum(total_scores) / len(total_scores) if total_scores else 0
        data["Average"] = round(average_score, 2)

        subject_avg = subject_avg_of_avgs.get(data["Subject"], 0)
        subject_avg = round(subject_avg, 2)

        average_score = data["Average"]
        if average_score >= 90:
            data["Grade"] = "A1"
            data["Comments"] = "Distiction"
        elif average_score >= 80:
            data["Grade"] = "B2"
            data["Comments"] = "Excellent"
        elif average_score >= 75:
            data["Grade"] = "B3"
            data["Comments"] = "Very Good"
        elif average_score >= 70:
            data["Grade"] = "C4"
            data["Comments"] = "Credit"
        elif average_score >= 65:
            data["Grade"] = "C5"
            data["Comments"] = "Credit"
        elif average_score >= 60:
            data["Grade"] = "C6"
            data["Comments"] = "Credit"
        elif average_score >= 50:
            data["Grade"] = "P"
            data["Comments"] = "Pass"
        elif average_score < 50:
            data["Grade"] = "F"
            data["Comments"] = "Fail"
        else:
            data["Grade"] = "NG"
            data["Comments"] = "None"

        # Add the subject data to the cumulative result table data
        cumulative_result_data.append([
            data["Subject"],
            data["CA"],
            data["Exam"],
            data["Total"],
            data["1st Term"],
            data["2nd Term"],
            data["Average"],
            data["Grade"],
            "",  # Leave Position empty for now
            '',
            '', #lowest average
            '', #highest average
            subject_avg,
            data["Comments"]
        ])

        total_subject_averages += data["Average"]
        subject_count += 1

    for subject in all_subjects:
        highest_average = float('-inf')
        lowest_average = float('inf')
        for std, averages in student_subject_averages.items():
            if subject in averages:
                average = averages[subject]
                if average > highest_average:
                    highest_average = average
                if average < lowest_average:
                    lowest_average = average
        highest_averages[subject] = highest_average
        lowest_averages[subject] = lowest_average

    # Fill in placeholders for lowest and highest averages in cumulative_result_data
    for row in cumulative_result_data[1:]:
        subject = row[0]
        row[10] = lowest_averages.get(subject, "")  # Fill in lowest average placeholder
        row[11] = highest_averages.get(subject, "")

    student_positions = []
    for subject in all_subjects:
        # Sort students based on their average scores for the current subject
        sorted_students = sorted(student_subject_averages.items(), key=lambda x: x[1].get(subject, 0), reverse=True)

        position = 0
        prev_average = None

        # Iterate through sorted students and update positions
        for std, averages in sorted_students:
            if subject in averages:
                average = averages[subject]
                if average != prev_average:
                    prev_average = average
                    position += 1

                # Add student ID, subject title, and position to student_positions list
                student_positions.append({
                    'student_id': std.id,
                    'subject_title': subject,
                    'position': position
                })

    for x in cumulative_result_data[1:]:  # Exclude the header row
        subject_title = x[0]  # Assuming subject title is at index 0
        position = 0
        total_students_in_subject = 0

        # Search for the subject in the student_positions dictionary
        for d in student_positions:
            if d['student_id'] == student.student.id and d['subject_title'] == subject_title:
                position = d['position']
            if d['subject_title'] == subject_title:
                total_students_in_subject += 1

        # Update the position in the cumulative result data at index 8
        x[8] = position
        # Update the 'out of' column at index 9 with the total number of students in the subject
        x[9] = total_students_in_subject


    final_average = round(total_subject_averages / subject_count, 2) if subject_count > 0 else 0

    total_subject_avg = 0
    total_subject_count = len(subject_avg_of_avgs)

    # Iterate through each subject average and add it to the total
    for subject, avg in subject_avg_of_avgs.items():
        total_subject_avg += avg

    # Calculate the average of all averages
    average_of_all_averages = total_subject_avg / total_subject_count

    # Round the average to two decimal places
    average_of_all_averages = round(average_of_all_averages, 2)

    if final_average >= 90:
        custom_text3[1] = 'Final Grade: A1'
    elif final_average >= 80:
        custom_text3[1] = 'Final Grade: B2'
    elif final_average >= 75:
        custom_text3[1] = 'Final Grade: B3'
    elif final_average >= 70:
        custom_text3[1] = 'Final Grade: C4'
    elif final_average >= 65:
        custom_text3[1] = 'Final Grade: C5'
    elif final_average >= 60:
        custom_text3[1] = 'Final Grade: C6'
    elif final_average >= 50:
        custom_text3[1] = 'Final Grade: P'
    elif final_average < 50:
        custom_text3[1] = 'Final Grade: F'
    else:
        custom_text3[1] = 'Final Grade: NG'

    # Update the custom_text3 list with the final average
    custom_text3[0] = f"Final Ave: {final_average}"
    custom_text2[0] = f"Class Average: {average_of_all_averages}"
    custom_text2[1] = f"Highest Ave. in Class: {highest_average_in_class}"
    custom_text2[2] = f"Lowest Ave. in Class: {lowest_average_in_class}"
    custom_text1[2] = f"No. in Class: {students_in_department.count()}"

    custom_text_paragraphs3 = []
    for text in custom_text3:
        custom_text_paragraph3 = Paragraph(text, custom_text_style_first_line if text == custom_text3[0] else custom_text_style)
        custom_text_paragraphs3.append(custom_text_paragraph3)

    custom_text_paragraphs2 = []
    for text in custom_text2:
        custom_text_paragraph2 = Paragraph(text, custom_text_style_first_line if text == custom_text2[0] else custom_text_style)
        custom_text_paragraphs2.append(custom_text_paragraph2)

    custom_text_paragraphs1 = []
    for text in custom_text1:
        custom_text_paragraph1 = Paragraph(text, custom_text_style_first_line if text == custom_text1[2] else custom_text_style)
        custom_text_paragraphs1.append(custom_text_paragraph1)

    combined_table = Table([[custom_text_paragraphs, custom_text_paragraphs1, custom_text_paragraphs2, custom_text_paragraphs3]], colWidths=[5 * doc.width / 12, 2.2 * doc.width / 12, 3 * doc.width / 12, 1.8 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)

    # Create the cumulative result table with a header row
    cumulative_result_table = Table(cumulative_result_data, repeatRows=1)

    small_font_size = 8
    # Set table style
    styles = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), small_font_size),  # Set font size for all cells
    ])
    cumulative_result_table.setStyle(styles)

    students_in_department = Student.objects.filter(student__department=student.student.department)

    elements.append(cumulative_result_table)
    styles = getSampleStyleSheet()
    first_line_table = Table([
        [Paragraph("GRADE DETAILS:", styles['Normal']), None, Paragraph("Total No. of Students: " + str(students_in_department.count()), styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])

    # Add the custom table to the elements list
    elements.append(first_line_table)
    # Add the second line of text
    elements.append(Paragraph("[A1 = 90-100, B2 = 80-89, B3 = 75-79, C4 = 70-74, C5 = 65-69, C6 = 60-64, P = 50-59, F9 = 0-49]", styles['Normal']))

    elements.append(Paragraph("SCALE", styles['Heading4']))
    table1 = Table([
        [Paragraph("5 - Excellence Degree of Observable Trait", styles['Normal']), None, Paragraph("4 - Good Level of Observable Trait", styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])
    table2 = Table([
        [Paragraph("3 - Fair But Acceptable Level of Observable Trait", styles['Normal']), None, Paragraph("2 - Poor Level of Observable Trait", styles['Normal'])]
    ], colWidths=[6 * doc.width / 12, 1 * doc.width / 12, 5 * doc.width / 12])

    elements.append(table1)
    elements.append(table2)
    elements.append(Paragraph("1 - No Observable Trait", styles['Normal']))
    elements.append(Spacer(1,6))

    principal_remark = ""
    if final_average >= 50:
        principal_remark = "PROMOTED"
    elif final_average < 50:
        principal_remark = "REPEAT"
    else:
        principal_remark = "None"

    table3 = Table([
        [Paragraph("CLASS TEACHER: " + class_teacher.teacher.get_full_name.upper(), styles['Normal']), None, Paragraph(f"<b>HEAD TEACHER'S REMARK: {principal_remark}</b>", styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])

    elements.append(table3)
    elements.append(Paragraph("CLASS TEACHER'S COMMENT: " + student.comments, styles['Normal']))

    next_term_begins = current_term.next_term_begins
    fifth_table_data = [
        ["NEXT TERM BEGINS: " + str(next_term_begins.strftime("%B %d, %Y"))],
    ]

    fourth_table_data = [
        ["HEAD TEACHER'S SIGN", Image('/home/teymcdgk/NHIS/static/img/head_teacher.png')],
    ]

    fourth_table = Table(fourth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    fifth_table = Table(fifth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    section2 = [fifth_table, fourth_table]
    elements.append(Table([section2], colWidths=[4 * inch, 4 * inch]))

    doc.build(elements)

    # Create a copy of the buffer before it's closed
    buffer_copy = BytesIO(buffer.getvalue())
    # Rewind the buffer.
    buffer.seek(0)

    # Create an HttpResponse with the PDF attachment
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{student.student.get_full_name.upper()} {current_session} Session Cumulative Report Sheet Result.pdf"'

    return buffer_copy.getvalue()


def send_email_with_attachment(to_email, attachment_data):
    current_term = Term.objects.get(is_current_term=True)
    current_session = Session.objects.get(is_current_session=True)
    subject = f"NUURUL HUDA ISLAMIC SCHOOLS End of {current_term} Term {current_session} Session Student's Result"
    message = f'Attached is the {current_term} Term {current_session} Session Result of Your Child.'
    from_email = settings.DEFAULT_FROM_EMAIL

    email = EmailMessage(subject, message, from_email, [to_email])
    email.attach('student_results.pdf', attachment_data, 'application/pdf')
    email.send()


def send_student_results(request):
    if request.method == 'POST':
        selected_students = request.POST.getlist('selected_students')

        for student_id in selected_students:
            student = get_object_or_404(Student, id=int(student_id))  # Ensure student_id is an integer

            # Use the existing function to generate the PDF
            pdf_data = email_result(student_id)

            # Send email with PDF attachment
            send_email_with_attachment(student.student.email, pdf_data)

        messages.success(request, 'Results sent successfully!')
        return redirect('admin_send_result')

    # Handle GET request if needed
    return HttpResponse("Method not allowed", status=405)


def send_student_cummulative_results(request):
    if request.method == 'POST':
        selected_students = request.POST.getlist('selected_students')

        for student_id in selected_students:
            student = get_object_or_404(Student, id=int(student_id))  # Ensure student_id is an integer

            # Use the existing function to generate the PDF
            pdf_data = email_cummulative_result(student_id)

            # Send email with PDF attachment
            send_email_with_attachment(student.student.email, pdf_data)

        messages.success(request, 'Results sent successfully!')
        return redirect('admin_send_cummulative_result')

    # Handle GET request if needed
    return HttpResponse("Method not allowed", status=405)



from django.views import View
from django.db.models import Sum


class DepartmentStudentListView(View):

    template_name = 'department_student_list.html'

    def get(self, request, *args, **kwargs):
        is_admin = request.user.is_superuser

        if is_admin:
            # If the user is an admin, display all departments
            departments = Program.objects.all()
        else:
            # If the user is not an admin, check if they are a class teacher
            is_class_teacher = request.user.is_class_teacher

            if is_class_teacher:
                # If the user is a class teacher, display only their department
                class_teacher_department = request.user.get_class_teacher_department()
                departments = Program.objects.filter(id=class_teacher_department.id)
            else:
                # If the user is neither an admin nor a class teacher, handle accordingly
                # You can customize this part based on your requirements
                departments = Program.objects.none()

        context = {
            'departments': departments,
        }

        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        department_id = request.POST.get('department')
        department = Program.objects.get(id=department_id)
        students = Student.objects.filter(student__department=department)
        current_term = Term.objects.get(is_current_term=True)

        for student in students:
            # Filter taken subjects for the current term
            taken_subjects = TakenSubject.objects.filter(student=student, subject__term=current_term, total__isnull=False, total__gt=0)

            # Calculate total marks for each subject
            subject_totals = {}
            for taken_subject in taken_subjects:
                subject_title = taken_subject.subject.title
                subject_total = float(taken_subject.c_a) + float(taken_subject.exam)

                if subject_title not in subject_totals:
                    subject_totals[subject_title] = 0

                subject_totals[subject_title] += subject_total

            # Add subject_totals to student
            student.subject_totals = subject_totals

            # Calculate total score and average
            student.total_score = taken_subjects.aggregate(Sum('total'))['total__sum'] or 0
            student.average_score = taken_subjects.aggregate(Avg('total'))['total__avg'] or 0

        # Sort students by total score in descending order
        students = sorted(students, key=lambda x: x.total_score, reverse=True)

        # Assign positions based on the sorted order
        for i, student in enumerate(students, start=1):
            student.position = i

        context = {
            'departments': Program.objects.all(),
            'selected_department': department,
            'students': students,
        }


        return render(request, self.template_name, context)




class ManageSchoolFeesItemsListView(ListView):
    model = ManageSchoolFeesItems
    template_name = 'fee_management/manage_school_fees_items_list.html'
    context_object_name = 'fee_items'

    def get_queryset(self):
        # Return items ordered by 'created_at' in descending order
        return ManageSchoolFeesItems.objects.all().order_by('-created_at')


class ManageSchoolFeesItemsCreateView(CreateView):
    model = ManageSchoolFeesItems
    form_class = ManageSchoolFeesItemsForm
    template_name = 'fee_management/manage_school_fees_items_form.html'
    success_url = reverse_lazy('fee_items_list')


class ManageSchoolFeesItemsUpdateView(UpdateView):
    model = ManageSchoolFeesItems
    form_class = ManageSchoolFeesItemsForm
    template_name = 'fee_management/manage_school_fees_items_form.html'
    success_url = reverse_lazy('fee_items_list')


class ManageSchoolFeesItemsDeleteView(DeleteView):
    model = ManageSchoolFeesItems
    template_name = 'fee_management/manage_school_fees_items_confirm_delete.html'
    success_url = reverse_lazy('fee_items_list')



class ProgramListView(ListView):
    model = Program
    template_name = 'program_management/program_list.html'
    context_object_name = 'programs'


class StudentsListView(ListView):
    model = Student
    template_name = 'program_management/student_list.html'
    context_object_name = 'students'

    def get_queryset(self):
        program_id = self.kwargs.get('program_id')
        return Student.objects.filter(student__department_id=program_id)


def assign_scholarship(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    current_term = Term.objects.filter(is_current_term=True).first()
    scholarship = Scholarship.objects.filter(student=student, term=current_term).first()

    if request.method == 'POST':
        form = ScholarshipForm(request.POST, instance=scholarship)
        if form.is_valid():
            scholarship = form.save(commit=False)
            scholarship.student = student
            scholarship.save()
            messages.success(request, "Scholarship assigned successfully.")
            return redirect('manage_student_school_fees', student_id=student.id)
    else:
        form = ScholarshipForm(instance=scholarship)

    return render(request, 'fee_management/assign_scholarship.html', {
        'student': student,
        'form': form,
    })

@login_required

def update_student_discount(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    program = student.student.department
    current_term = Term.objects.filter(is_current_term=True).first()
    fee_items = ManageSchoolFeesItems.objects.filter(program=program, term=current_term)

    if request.method == 'POST':
        form = StudentDiscountForm(request.POST, fee_items=fee_items)
        if form.is_valid():
            discount = form.save(commit=False)
            discount.student = student
            discount.save()
            messages.success(request, f'Successfully recorded a discount for {student}.')
            return redirect('update_student_discount', student_id=student.id)
    else:
        form = StudentDiscountForm(fee_items=fee_items)

    # Prepare discount data for each fee item
    discounts_data = {}
    for fee_item in fee_items:
        discounts = StudentDiscount.objects.filter(student=student, fee_item=fee_item, term=current_term)
        if discounts.exists():
            discounts_data[fee_item.id] = discounts.first()  # Get the first discount if multiple exist

    return render(request, 'program_management/update_discount.html', {
        'form': form,
        'student': student,
        'fee_items': fee_items,
        'discounts_data': discounts_data,
    })



@login_required

def edit_student_discount(request, pk):
    discount = get_object_or_404(StudentDiscount, pk=pk)
    if request.method == 'POST':
        form = StudentDiscountForm(request.POST, instance=discount)
        if form.is_valid():
            discount = form.save(commit=False)
            # Validate that percentage does not exceed 100
            if discount.discount_type == 'percentage' and discount.amount > 100:
                messages.error(request, "Percentage discount cannot exceed 100%.")
            else:
                discount.save()
                messages.success(request, 'Discount updated successfully.')
                return redirect(reverse('update_student_discount', kwargs={'student_id': discount.student.id}))
    else:
        form = StudentDiscountForm(instance=discount)

    return render(request, 'program_management/edit_discount.html', {
        'form': form,
        'discount': discount,
    })


# Delete Discount View
@login_required

def delete_student_discount(request, pk):
    discount = get_object_or_404(StudentDiscount, pk=pk)
    student_id = discount.student.id
    if request.method == 'POST':
        discount.delete()
        messages.success(request, 'Discount deleted successfully.')
        return redirect(reverse('update_student_discount', kwargs={'student_id': student_id}))

    return render(request, 'program_management/delete_discount.html', {
        'discount': discount,
    })


@login_required
def manage_student_school_fees(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    current_term = Term.objects.filter(is_current_term=True).first()
    current_session = Session.objects.filter(is_current_session=True).first()

    # Check for any assigned scholarships
    scholarship = Scholarship.objects.filter(student=student, term=current_term).first()
    has_full_scholarship = student.scholarship_set.filter(amount=100, term=current_term).exists()

    # Fetch the removed fee items for this student
    removed_items = RemovedFeeItem.objects.filter(student=student, term=current_term).values_list('fee_item', flat=True)

    # Fetch all fee items for the current term and session
    current_fee_items = ManageSchoolFeesItems.objects.filter(
        program=student.student.department,
        term=current_term,
        session=current_session
    ).exclude(id__in=removed_items).order_by('name')

    # Fetch existing StudentSchoolFee records for the student for the current term
    existing_fees = StudentSchoolFee.objects.filter(student=student, term=current_term)

    # Get fee items currently assigned to the student
    existing_fee_items = existing_fees.values_list('fee_item', flat=True)

    # Determine fee items to be added
    fee_items_to_add = current_fee_items.exclude(id__in=existing_fee_items)

    # Automatically add new fee items to the student's invoice
    for fee_item in fee_items_to_add:
        StudentSchoolFee.objects.get_or_create(
            student=student,
            fee_item=fee_item,
            term=current_term,
            defaults={
                'original_amount': fee_item.amount,
                'status': 'unpaid',
            }
        )

    # Refresh the selected items after adding fee items
    selected_items = StudentSchoolFee.objects.filter(student=student, term=current_term).order_by('fee_item__name')

    # Logic for discounts, payments, and form handling
    item_discounts = []
    final_bill = 0
    total_discount = 0
    total_amount_paid = 0

    # Calculate discount and amount after discount for each selected item
    for item in selected_items:
        item_discount = 0  # Reset the discount for each item

        # Apply individual discounts from the StudentDiscount model
        student_discounts = StudentDiscount.objects.filter(student=student, fee_item=item.fee_item, term=current_term)
        for discount in student_discounts:
            if discount.discount_type == 'percentage':
                item_discount += (item.original_amount * discount.amount / 100)
            elif discount.discount_type == 'fixed':
                item_discount += min(discount.amount, item.original_amount)

        # Apply scholarship if available
        if scholarship:
            if scholarship.scholarship_type == 'percentage':
                scholarship_discount = (item.original_amount * scholarship.amount / 100)
                item_discount += scholarship_discount
            elif scholarship.scholarship_type == 'fixed' and scholarship.apply_to_all_fees:
                scholarship_discount = min(scholarship.amount, item.original_amount)
                item_discount += scholarship_discount

        # Ensure that the discount doesn't exceed the original amount
        item_discount = min(item_discount, item.original_amount)

        # Calculate total after discount for this item
        total_after_discount = item.original_amount - item_discount

        # Track discounts and amounts
        item_discounts.append({
            'item': item,
            'discount': item_discount,
            'total_after_discount': total_after_discount,
        })

        final_bill += total_after_discount
        total_discount += item_discount

        # Calculate the total amount paid by summing up related StudentPayment records
        payments = item.payments.filter(term=current_term)  # Related payments through 'payments' related_name
        item_total_paid = sum(payment.amount_paid for payment in payments)
        total_amount_paid += item_total_paid

    # Calculate the balance outstanding
    balance_outstanding = final_bill - total_amount_paid

    # Initialize payment form
    payment_form = PaymentForm()

    if request.method == 'POST':
        if 'add_to_invoice' in request.POST:
            selected_fee_ids = request.POST.getlist('fee_items')
            selected_fees = ManageSchoolFeesItems.objects.filter(id__in=selected_fee_ids)

            for fee_item in selected_fees:
                if not selected_items.filter(fee_item=fee_item).exists():
                    StudentSchoolFee.objects.get_or_create(
                        student=student,
                        fee_item=fee_item,
                        term=current_term,
                        defaults={
                            'original_amount': fee_item.amount,
                            'status': 'unpaid',
                        }
                    )

                    messages.success(request, f'{fee_item.name} added successfully.')

            return redirect('manage_student_school_fees', student_id=student.id)

        elif 'remove_fee_item' in request.POST:
            fee_item_id = request.POST.get('remove_fee_item')

            # Remove the fee item from the student's current invoice
            StudentSchoolFee.objects.filter(student=student, fee_item_id=fee_item_id, term=current_term).delete()

            # Track the removal of the fee item to prevent it from being automatically re-added
            fee_item = get_object_or_404(ManageSchoolFeesItems, pk=fee_item_id)
            RemovedFeeItem.objects.get_or_create(student=student, fee_item=fee_item, term=current_term)

            messages.success(request, 'Item removed successfully.')
            return redirect('manage_student_school_fees', student_id=student.id)


        elif 'make_payment' in request.POST:
            payment_form = PaymentForm(request.POST)
            if payment_form.is_valid():
                amount_paid = payment_form.cleaned_data['amount_paid']
                remaining_amount = amount_paid

                # Handle payments and update statuses
                for item_discount in item_discounts:
                    item = item_discount['item']
                    total_after_discount = item_discount['total_after_discount']
                    amount_for_item = min(remaining_amount, total_after_discount)
                    remaining_amount -= amount_for_item

                    # Save the payment
                    Payment.objects.create(
                        student_fee=item,
                        amount_paid=amount_for_item,
                        payment_method=payment_form.cleaned_data['payment_method'],
                        bank=payment_form.cleaned_data['bank'],
                        teller_no=payment_form.cleaned_data['teller_no'],
                        payment_date=payment_form.cleaned_data['payment_date'],
                        term=current_term,
                    )

                    # Update the status of the fee item
                    if amount_for_item >= total_after_discount:
                        item.status = 'completed'
                    elif amount_for_item > 0:
                        item.status = 'uncompleted'
                    else:
                        item.status = 'unpaid'
                    item.save()

                    if remaining_amount <= 0:
                        break

                messages.success(request, "Payment made successfully.")
                return redirect('manage_student_school_fees', student_id=student.id)
            else:
                messages.error(request, "Please correct the errors below.")

    # Filter fee items that are not already added to the invoice
    fee_items = ManageSchoolFeesItems.objects.filter(program=student.student.department, term=current_term)
    fee_items = fee_items.exclude(id__in=[item.fee_item.id for item in selected_items])

    return render(request, 'program_management/manage_school_fees.html', {
        'student': student,
        'selected_items': selected_items,
        'fee_items': fee_items,
        'payment_form': payment_form,
        'item_discounts': item_discounts,
        'final_bill': final_bill,
        'total_discount': total_discount,
        'total_amount_paid': total_amount_paid,
        'balance_outstanding': balance_outstanding,
        'has_full_scholarship': has_full_scholarship,
    })



@login_required

def edit_student_fee(request, fee_id):
    fee = get_object_or_404(StudentSchoolFee, pk=fee_id)

    if request.method == 'POST':
        form = StudentSchoolFeeForm(request.POST, instance=fee)
        if form.is_valid():
            form.save()
            messages.success(request, 'Fee item updated successfully.')
            return redirect('manage_student_school_fees', student_id=fee.student.id)
    else:
        form = StudentSchoolFeeForm(instance=fee)

    return render(request, 'program_management/edit_student_fee.html', {
        'form': form,
        'fee': fee,
    })


@login_required

def delete_student_fee(request, fee_id):
    fee = get_object_or_404(StudentSchoolFee, pk=fee_id)

    if request.method == 'POST':
        fee.delete()
        messages.success(request, 'Fee item deleted successfully.')
        return redirect('manage_student_school_fees', student_id=fee.student.id)

    return render(request, 'program_management/delete_student_fee.html', {
        'fee': fee,
    })



def fee_report(request):
    # Fetching filter parameters
    selected_program_id = request.GET.get('program', None)
    selected_term_id = request.GET.get('term', None)
    selected_session_id = request.GET.get('session', None)
    payment_status = request.GET.get('payment_status', None)
    has_scholarship = request.GET.get('has_scholarship', None)
    has_discount = request.GET.get('has_discount', None)

    # Fetch current session and term if not specified
    current_session = Session.objects.filter(is_current_session=True).first()
    current_term = Term.objects.filter(is_current_term=True).first()

    # Fetch the selected session, term, and program
    selected_session = Session.objects.filter(id=selected_session_id or current_session.id).first()
    selected_term = Term.objects.filter(id=selected_term_id, session=selected_session).first()

    # Fetch the selected program (if provided)
    selected_program = Program.objects.filter(id=selected_program_id).first() if selected_program_id else None

    # Initialize the report_data list, but don't fetch students yet
    report_data = []

    # Only fetch and process students when the filter form is submitted
    if selected_program_id or selected_term_id or selected_session_id or payment_status or has_scholarship or has_discount:
        # Fetch students based on the selected program
        students = User.objects.filter(is_student=True)
        if selected_program:
            students = students.filter(department=selected_program)

        # Prepare report data
        for student_user in students:
            try:
                student = Student.objects.get(student=student_user)

                # Fetch the student's selected fee items for the term and session
                student_fees = StudentSchoolFee.objects.filter(student=student, term=selected_term)

                total_original_amount = 0
                total_discounted_amount = 0
                total_paid_amount = 0

                # Fetch scholarships and discounts for the student
                scholarships = Scholarship.objects.filter(student=student, term=selected_term)
                discounts = StudentDiscount.objects.filter(student=student, term=selected_term)

                for fee in student_fees:
                    total_original_amount += fee.original_amount

                    # Initialize total discount to 0 for each fee
                    item_discount = 0  # Reset the discount for each item

                    # Apply individual discounts from the StudentDiscount model
                    student_discounts = StudentDiscount.objects.filter(student=student, fee_item=fee.fee_item, term=selected_term)

                    # Apply percentage-based discounts first
                    for discount in student_discounts:
                        if discount.discount_type == 'percentage':
                            item_discount += (fee.original_amount * discount.amount / 100)

                    # Apply fixed-amount discounts afterward
                    for discount in student_discounts:
                        if discount.discount_type == 'fixed':
                            item_discount += min(discount.amount, fee.original_amount)

                    # Apply scholarships (after all discounts are applied)
                    if scholarships:
                        for scholarship in scholarships:
                            if scholarship.scholarship_type == 'percentage':
                                item_discount += (fee.original_amount * scholarship.amount / 100)
                            elif scholarship.scholarship_type == 'fixed' and scholarship.apply_to_all_fees:
                                item_discount += min(scholarship.amount, fee.original_amount)

                    # Ensure that the discount doesn't exceed the original amount
                    item_discount = min(item_discount, fee.original_amount)

                    # Calculate total after discount for this fee
                    discounted_amount = fee.original_amount - item_discount

                    # Track the total discounted amount and payment made for this fee
                    total_discounted_amount += discounted_amount

                    # Calculate the total amount paid by summing up related StudentPayment records
                    payments = fee.payments.filter(term=selected_term)
                    total_paid_amount += sum(payment.amount_paid for payment in payments)

                # Calculate balance outstanding
                balance_outstanding = total_discounted_amount - total_paid_amount

                # Determine if the student has a scholarship and discount
                has_scholarship_flag = scholarships.exists()
                has_discount_flag = discounts.exists()

                # Add data for this student to the report
                report_data.append({
                    'student': student_user,
                    'total_original_amount': total_original_amount,
                    'total_discounted_amount': total_discounted_amount,
                    'total_paid_amount': total_paid_amount,
                    'balance_outstanding': balance_outstanding,
                    'has_scholarship': has_scholarship_flag,
                    'has_discount': has_discount_flag,
                })

            except Student.DoesNotExist:
                # Handle case where the User does not have an associated Student instance
                report_data.append({
                    'student': student_user,
                    'total_original_amount': 0,
                    'total_discounted_amount': 0,
                    'total_paid_amount': 0,
                    'balance_outstanding': 0,
                    'has_scholarship': False,
                    'has_discount': False,
                    'error': 'No Student record found for this user.',
                })

        # Apply filters for payment status, scholarships, and discounts
        if payment_status == 'paid':
            report_data = [data for data in report_data if data['total_paid_amount'] >= data['total_discounted_amount']]
        elif payment_status == 'partial':
            report_data = [data for data in report_data if 0 < data['total_paid_amount'] < data['total_discounted_amount']]
        elif payment_status == 'unpaid':
            report_data = [data for data in report_data if data['total_paid_amount'] == 0]

        if has_scholarship == 'yes':
            report_data = [data for data in report_data if data['has_scholarship']]
        elif has_scholarship == 'no':
            report_data = [data for data in report_data if not data['has_scholarship']]

        if has_discount == 'yes':
            report_data = [data for data in report_data if data['has_discount']]
        elif has_discount == 'no':
            report_data = [data for data in report_data if not data['has_discount']]

    # Additional data for filters and totals
    programs = Program.objects.all()
    sessions = Session.objects.all()
    terms = Term.objects.filter(session=selected_session)

    total_original_amount = sum(entry['total_original_amount'] for entry in report_data)
    total_discounted_amount = sum(entry['total_discounted_amount'] for entry in report_data)
    total_paid_amount = sum(entry['total_paid_amount'] for entry in report_data)
    balance_outstanding = sum(entry['balance_outstanding'] for entry in report_data)

    context = {
        'report_data': report_data,
        'programs': programs,
        'sessions': sessions,
        'terms': terms,
        'selected_program': selected_program,
        'selected_term': selected_term,
        'selected_session': selected_session,
        'payment_status': payment_status,
        'has_scholarship': has_scholarship,
        'has_discount': has_discount,
        'total_original_amount': total_original_amount,
        'total_discounted_amount': total_discounted_amount,
        'total_paid_amount': total_paid_amount,
        'balance_outstanding': balance_outstanding,
    }

    return render(request, 'reports/fee_report.html', context)




def render_to_pdf(template_src, context_dict):
    # template = get_template(template_src)
    # html = template.render(context_dict)
    # result = BytesIO()
    # pdf = pisa.CreatePDF(BytesIO(html.encode("UTF-8")), dest=result)
    # pdf = result.getvalue()
    # return pdf
    pass


def fee_report_pdf(request):
    selected_program_id = request.GET.get('program', None)
    selected_term_id = request.GET.get('term', None)
    selected_session_id = request.GET.get('session', None)
    payment_status = request.GET.get('payment_status', None)
    has_scholarship = request.GET.get('has_scholarship', None)
    has_discount = request.GET.get('has_discount', None)

    # Fetch current session and term if not specified
    current_session = Session.objects.filter(is_current_session=True).first()
    current_term = Term.objects.filter(is_current_term=True).first()

    # Fetch the selected session, term, and program
    selected_session = Session.objects.filter(id=selected_session_id or current_session.id).first()
    selected_term = Term.objects.filter(id=selected_term_id, session=selected_session).first()
    selected_program = Program.objects.filter(id=selected_program_id).first() if selected_program_id else None

    # Fetch fee items for the selected term and session
    fee_items = ManageSchoolFeesItems.objects.filter(term=selected_term, session=selected_session)

    # Fetch students based on the selected program
    students = User.objects.filter(is_student=True)
    if selected_program:
        students = students.filter(department=selected_program)

    # Prepare report data
    report_data = []
    for student_user in students:
        try:
            student = Student.objects.get(student=student_user)

            # Fetch the student's fees for the selected term and session
            student_fees = StudentSchoolFee.objects.filter(student=student, fee_item__in=fee_items)

            total_original_amount = 0
            total_discounted_amount = 0
            total_paid_amount = 0

            # Fetch scholarships for the student
            scholarships = Scholarship.objects.filter(student=student, term=selected_term)
            # Fetch discounts for the student
            discounts = StudentDiscount.objects.filter(student=student, term=selected_term)

            for fee in student_fees:
                total_original_amount += fee.original_amount

                # Initialize total discount to 0 for each fee
                item_discount = 0  # Reset the discount for each item

                # Apply individual discounts from the StudentDiscount model
                student_discounts = StudentDiscount.objects.filter(student=student, fee_item=fee.fee_item, term=selected_term)

                # Apply percentage-based discounts first
                for discount in student_discounts:
                    if discount.discount_type == 'percentage':
                        item_discount += (fee.original_amount * discount.amount / 100)

                # Apply fixed-amount discounts afterward
                for discount in student_discounts:
                    if discount.discount_type == 'fixed':
                        item_discount += min(discount.amount, fee.original_amount)

                # Apply scholarships (after all discounts are applied)
                if scholarships:
                    for scholarship in scholarships:
                        if scholarship.scholarship_type == 'percentage':
                            item_discount += (fee.original_amount * scholarship.amount / 100)
                        elif scholarship.scholarship_type == 'fixed' and scholarship.apply_to_all_fees:
                            item_discount += min(scholarship.amount, fee.original_amount)

                # Ensure that the discount doesn't exceed the original amount
                item_discount = min(item_discount, fee.original_amount)

                # Calculate total after discount for this fee
                discounted_amount = fee.original_amount - item_discount

                # Track the total discounted amount and payment made for this fee
                total_discounted_amount += discounted_amount

                # Calculate the total amount paid by summing up related StudentPayment records
                payments = fee.payments.filter(term=selected_term)
                total_paid_amount += sum(payment.amount_paid for payment in payments)


            # Calculate balance outstanding
            balance_outstanding = total_discounted_amount - total_paid_amount

            # Determine if the student has a scholarship and discount
            has_scholarship_flag = scholarships.exists()
            has_discount_flag = discounts.exists()

            # Add data for this student to the report
            report_data.append({
                'student': student_user,
                'total_original_amount': total_original_amount,
                'total_discounted_amount': total_discounted_amount,
                'total_paid_amount': total_paid_amount,
                'balance_outstanding': balance_outstanding,
                'has_scholarship': has_scholarship_flag,
                'has_discount': has_discount_flag,
            })

        except Student.DoesNotExist:
            # Handle case where the User does not have an associated Student instance
            report_data.append({
                'student': student_user,
                'total_original_amount': 0,
                'total_discounted_amount': 0,
                'total_paid_amount': 0,
                'balance_outstanding': 0,
                'has_scholarship': False,
                'has_discount': False,
                'error': 'No Student record found for this user.',
            })

    # Apply filters
    if payment_status == 'paid':
        report_data = [data for data in report_data if data['total_paid_amount'] >= data['total_discounted_amount']]
    elif payment_status == 'partial':
        report_data = [data for data in report_data if data['total_paid_amount'] > 0 and data['total_paid_amount'] < data['total_discounted_amount']]
    elif payment_status == 'unpaid':
        report_data = [data for data in report_data if data['total_paid_amount'] == 0]

    if has_scholarship == 'yes':
        report_data = [data for data in report_data if data['has_scholarship']]
    elif has_scholarship == 'no':
        report_data = [data for data in report_data if not data['has_scholarship']]

    if has_discount == 'yes':
        report_data = [data for data in report_data if data['has_discount']]
    elif has_discount == 'no':
        report_data = [data for data in report_data if not data['has_discount']]

    total_original_amount = sum(entry['total_original_amount'] for entry in report_data)
    total_discounted_amount = sum(entry['total_discounted_amount'] for entry in report_data)
    total_paid_amount = sum(entry['total_paid_amount'] for entry in report_data)
    balance_outstanding = sum(entry['balance_outstanding'] for entry in report_data)
    has_scholarship = sum(entry['has_scholarship'] for entry in report_data)
    has_discount = sum(entry['has_discount'] for entry in report_data)


    context = {
        'report_data': report_data,
        'selected_program': selected_program,
        'selected_term': selected_term,
        'selected_session': selected_session,
        'payment_status': payment_status,
        'total_original_amount': total_original_amount,
        'total_discounted_amount': total_discounted_amount,
        'total_paid_amount': total_paid_amount,
        'balance_outstanding': balance_outstanding,
        'has_scholarship': has_scholarship,
        'has_discount': has_discount,
    }

    pdf = render_to_pdf('fee_report_pdf.html', context)
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="fee_report.pdf"'
    return response


def download_all_student_reports(request):
    current_term = Term.objects.get(is_current_term=True)
    current_session = Session.objects.get(is_current_session=True)

    department_id = request.GET.get('department_id')

    if not department_id:
        return HttpResponse("Department not selected", status=400)

    # Get the department
    department = get_object_or_404(Program, id=department_id)

    # Filter students based on the selected department
    students = Student.objects.filter(student__department=department)
    # Create a BytesIO buffer for the zip file
    zip_buffer = BytesIO()

    # Create a zip file object in memory
    with zipfile.ZipFile(zip_buffer, "w") as zip_file:
        for student in students:
            # Generate each student's PDF report
            pdf_buffer = generate_student_report_pdf_as_buffer(student.id)

            # Get student's full name for the PDF filename
            filename = f"{student.student.get_full_name}_{current_term}_Term_{current_session}_Session_Result.pdf"

            # Write the PDF to the zip file
            zip_file.writestr(filename, pdf_buffer.getvalue())

    # Set the response headers to return the zip file
    zip_buffer.seek(0)
    response = HttpResponse(zip_buffer, content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="{department.title.upper()} {current_session} {current_term} Term Students Report Sheet Result.zip"'

    return response


def generate_student_report_pdf_as_buffer(student_id):
    student = get_object_or_404(Student, id=student_id)
    current_session = Session.objects.get(is_current_session=True)
    terms = Term.objects.filter(session=current_session)
    current_term = Term.objects.get(is_current_term=True)

    class_teacher = None
    if student.student.department:
        try:
            class_teacher = ClassTeacher.objects.get(department=student.student.department)
        except ClassTeacher.DoesNotExist:
            pass

    # Create the PDF object using the buffer
    buffer = BytesIO()

    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=10, leftMargin=10, topMargin=7, bottomMargin=7)
    border_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal', showBoundary=1)

    border_frame.bottomPadding = 0.5 * inch
    border_frame.borderColor = colors.blue
    border_frame.borderWidth = 2

    template = PageTemplate(id='border', frames=[border_frame])
    doc.addPageTemplates([template])
    # Define a frame for the content
    content_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')
    doc.addPageTemplates([PageTemplate(id='content', frames=[content_frame])])

    styles = getSampleStyleSheet()

    elements = []

    custom_text = [
        "NUURUL HUDA ISLAMIC SCHOOLS",
        "Motto: LIGHT & GUIDANCE",
        "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria",
        '<b>CUMULATIVE REPORT SHEET FOR ' + str(current_session) + ' ACADEMIC SESSION</b>',
    ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Heading1']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    # Create a container for the logo and text
    logo_and_text = []


    logo = Image('/home/teymcdgk/NHIS/static/img/nurul_huda_logo.jpg', width=90, height=55)
    logo_and_text.append(logo)

    logo_and_text1 = []
    student_picture_path = student.student.picture.path
    pic = Image(student_picture_path, width=70, height=70)
    logo_and_text1.append(pic)

    combined_table = Table([[logo_and_text, custom_text_paragraphs, logo_and_text1]], colWidths=[2.2 * doc.width / 12, 7.8 * doc.width / 12, 2 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)

    custom_text = [
        'Name: ' + student.student.get_full_name.upper(),
        'Admission No.: ' + student.student.username,
        'Term: ' + str(current_term) + ' Term',
    ]

    custom_text1 = [
        'Session: ' + str(current_session),
        'Class: ' + str(student.student.department),
        "No. in Class: ",
    ]

    custom_text2 = [
        "Class Average: ",
        "Highest in Class: ",
        "Lowest in Class: ",
        ]

    custom_text3 = [
        "Final Ave: ",
        "Final Grade: ",
        "Days Absent: " + str(student.days_absent),
        ]

    custom_text_style = getSampleStyleSheet()['Normal']
    custom_text_style_first_line = getSampleStyleSheet()['Normal']

    custom_text_paragraphs = []
    for text in custom_text:
        custom_text_paragraph = Paragraph(text, custom_text_style_first_line if text == custom_text[0] else custom_text_style)
        custom_text_paragraphs.append(custom_text_paragraph)

    custom_text_paragraphs1 = []
    for text in custom_text1:
        custom_text_paragraph1 = Paragraph(text, custom_text_style_first_line if text == custom_text1[0] else custom_text_style)
        custom_text_paragraphs1.append(custom_text_paragraph1)


    custom_text_paragraphs3 = []
    for text in custom_text3:
        custom_text_paragraph3 = Paragraph(text, custom_text_style_first_line if text == custom_text3[0] else custom_text_style)
        custom_text_paragraphs3.append(custom_text_paragraph3)

    combined_table = Table([[custom_text_paragraphs, custom_text_paragraphs1, custom_text_paragraphs3]], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 3.5 * doc.width / 12, 1.5 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    taken_subjects = TakenSubject.objects.filter(
            student__student__id=student.student.id,
            subject__term=current_term
        ).exclude(c_a=0, exam=0, total=0)

    cumulative_result_data = [
        ["Subject", "CA", "Exam", "Total", "1st", "2nd", "Ave", "GRD", "POS", "Out of", "Low", "High", "C Ave", "Comm"]
    ]

    # Create a custom style for the "Lowest Score" header cell with two lines of text
    custom_style = ParagraphStyle(name="CustomHeaderStyle", alignment=1)  # Center alignment
    custom_style.leading = 8
    custom_style.textColor = colors.white

    # Create the "Lowest Score" header cell with two lines of text
    lowest_score_header = Paragraph("Low<br />in<br />Class", custom_style)
    highest_score_header = Paragraph("High<br />in<br />Class", custom_style)
    class_ave = Paragraph("Class<br />Ave", custom_style)
    first_term = Paragraph("1ST<br /> <br /> Term", custom_style)
    second_term = Paragraph("2ND<br /> <br /> Term", custom_style)
    comment = Paragraph("Comment", custom_style)
    out_of = Paragraph("Out<br /> <br />  of", custom_style)

    # Add the custom header cell to the table data
    cumulative_result_data[0][4] = first_term
    cumulative_result_data[0][5] = second_term
    cumulative_result_data[0][9] = out_of
    cumulative_result_data[0][10] = lowest_score_header
    cumulative_result_data[0][11] = highest_score_header
    cumulative_result_data[0][12] = class_ave
    cumulative_result_data[0][13] = comment

    # Create a dictionary to store subject data for all terms
    subject_data = {}
    total_subject_averages = 0
    subject_count = 0
    # Loop through the subjects of the current term (3rd term)
    for subject in taken_subjects:
        subject_title = subject.subject.title

        # Initialize subject data with zeros
        subject_data[subject_title] = {
            "Subject": subject_title,
            "CA": 0,
            "Exam": 0,
            "Total": 0,
            "1st Term": 0,
            "2nd Term": 0,
        }

    # Loop through the terms to collect data for each subject
    for term in terms:
        term_title = str(term)

        # Get all subjects for the current term
        subjects_in_term = TakenSubject.objects.filter(
            student__student__id=student.student.id,
            subject__term=term
        ).exclude(c_a=0, exam=0, total=0)

        # Update the subject data with scores for the current term
        for subject in subjects_in_term:
            subject_title = subject.subject.title
            if subject_title in subject_data:
                subject_data[subject_title]["CA"] = subject.c_a
                subject_data[subject_title]["Exam"] = subject.exam
                subject_data[subject_title]["Total"] = subject.total

                # Calculate the 1st Term and 2nd Term Totals
                if term_title == "First":
                    subject_data[subject_title]["1st Term"] = subject.total
                elif term_title == "Second":
                    subject_data[subject_title]["2nd Term"] = subject.total

    students_in_department = Student.objects.filter(student__department=student.student.department)

    # Create a dictionary to store the average scores of each student in each subject across all terms
    student_subject_averages = {}

    # Loop through all students in the department
    for student_in_department in students_in_department:
        student_name = student_in_department.student

        # Get all subjects taken by the current student across all terms
        taken_subjects = TakenSubject.objects.filter(student__student__id=student_in_department.student.id)

        # Create a dictionary to store the average scores of each subject for the current student
        subject_averages = {}

        # Loop through all subjects taken by the current student
        for subject in taken_subjects:
            subject_title = subject.subject.title

            # Get all scores of the current subject for the current student across all terms
            scores = TakenSubject.objects.filter(
                student__student__id=student_in_department.student.id,
                subject__title=subject_title,
                total__gt=0  # Exclude scores of zero
            ).values_list('total', flat=True)

            # Calculate the average score for the current subject
            if scores:
                average_score = sum(scores) / len(scores)
                subject_averages[subject_title] = round(average_score, 2)

        # Add the subject averages for the current student to the dictionary
        student_subject_averages[student_name] = subject_averages

    # Create a dictionary to store the average of averages for each student
    average_of_averages = {}

    # Iterate through each student in the department
    for std, subject_averages in student_subject_averages.items():
        # Calculate the average of the averages for the current student
        total_avg_sum = sum(subject_averages.values())
        count = len(subject_averages)
        avg_of_avg = total_avg_sum / count if count > 0 else 0

        # Store the result in the dictionary
        average_of_averages[std] = round(avg_of_avg, 2)

    # Initialize variables to store the highest and lowest averages
    highest_average_in_class = float('-inf')
    lowest_average_in_class = float('inf')

    # Iterate through each student in the average_of_averages dictionary
    for std, avg in average_of_averages.items():
        # Check if the current average is higher than the current highest average
        if avg > highest_average_in_class:
            highest_average_in_class = avg

        # Check if the current average is lower than the current lowest average
        if avg < lowest_average_in_class:
            lowest_average_in_class = avg


    all_subjects = set()
    for student_averages in student_subject_averages.values():
        all_subjects.update(student_averages.keys())

    # Initialize dictionaries to store highest and lowest averages for each subject
    highest_averages = {}
    lowest_averages = {}
    subject_avg_of_avgs = {}

    # Calculate highest and lowest averages for each subject
    for subject in all_subjects:
        total_avg_sum = 0
        count = 0
        highest_average = float('-inf')
        lowest_average = float('inf')

        for student_averages in student_subject_averages.values():
            if subject in student_averages:
                total_avg_sum += student_averages[subject]
                count += 1

        if count > 0:
            subject_avg_of_avgs[subject] = round(total_avg_sum / count, 2)
        else:
            subject_avg_of_avgs[subject] = 0

        for std, averages in student_subject_averages.items():
            if subject in averages:
                average = averages[subject]
                if average > highest_average:
                    highest_average = average
                if average < lowest_average:
                    lowest_average = average
        highest_averages[subject] = highest_average
        lowest_averages[subject] = lowest_average

    # Calculate the Average, Lowest, and Highest Scores
    for subject_title, data in subject_data.items():
        # Calculate the average score across all terms
        total_scores = [data["Total"], data["1st Term"], data["2nd Term"]]
        total_scores = [score for score in total_scores if score != 0]
        average_score = sum(total_scores) / len(total_scores) if total_scores else 0
        data["Average"] = round(average_score, 2)

        subject_avg = subject_avg_of_avgs.get(data["Subject"], 0)
        subject_avg = round(subject_avg, 2)

        average_score = data["Average"]
        if average_score >= 90:
            data["Grade"] = "A1"
            data["Comments"] = "Distiction"
        elif average_score >= 80:
            data["Grade"] = "B2"
            data["Comments"] = "Excellent"
        elif average_score >= 75:
            data["Grade"] = "B3"
            data["Comments"] = "Very Good"
        elif average_score >= 70:
            data["Grade"] = "C4"
            data["Comments"] = "Credit"
        elif average_score >= 65:
            data["Grade"] = "C5"
            data["Comments"] = "Credit"
        elif average_score >= 60:
            data["Grade"] = "C6"
            data["Comments"] = "Credit"
        elif average_score >= 50:
            data["Grade"] = "P"
            data["Comments"] = "Pass"
        elif average_score < 50:
            data["Grade"] = "F"
            data["Comments"] = "Fail"
        else:
            data["Grade"] = "NG"
            data["Comments"] = "None"

        # Add the subject data to the cumulative result table data
        cumulative_result_data.append([
            data["Subject"],
            data["CA"],
            data["Exam"],
            data["Total"],
            data["1st Term"],
            data["2nd Term"],
            data["Average"],
            data["Grade"],
            "",  # Leave Position empty for now
            '',
            '', #lowest average
            '', #highest average
            subject_avg,
            data["Comments"]
        ])

        total_subject_averages += data["Average"]
        subject_count += 1

    for subject in all_subjects:
        highest_average = float('-inf')
        lowest_average = float('inf')
        for std, averages in student_subject_averages.items():
            if subject in averages:
                average = averages[subject]
                if average > highest_average:
                    highest_average = average
                if average < lowest_average:
                    lowest_average = average
        highest_averages[subject] = highest_average
        lowest_averages[subject] = lowest_average

    # Fill in placeholders for lowest and highest averages in cumulative_result_data
    for row in cumulative_result_data[1:]:
        subject = row[0]
        row[10] = lowest_averages.get(subject, "")  # Fill in lowest average placeholder
        row[11] = highest_averages.get(subject, "")

    student_positions = []
    for subject in all_subjects:
        # Sort students based on their average scores for the current subject
        sorted_students = sorted(student_subject_averages.items(), key=lambda x: x[1].get(subject, 0), reverse=True)

        position = 0
        prev_average = None

        # Iterate through sorted students and update positions
        for std, averages in sorted_students:
            if subject in averages:
                average = averages[subject]
                if average != prev_average:
                    prev_average = average
                    position += 1

                # Add student ID, subject title, and position to student_positions list
                student_positions.append({
                    'student_id': std.id,
                    'subject_title': subject,
                    'position': position
                })

    for x in cumulative_result_data[1:]:  # Exclude the header row
        subject_title = x[0]  # Assuming subject title is at index 0
        position = 0
        total_students_in_subject = 0

        # Search for the subject in the student_positions dictionary
        for d in student_positions:
            if d['student_id'] == student.student.id and d['subject_title'] == subject_title:
                position = d['position']
            if d['subject_title'] == subject_title:
                total_students_in_subject += 1

        # Update the position in the cumulative result data at index 8
        x[8] = position
        # Update the 'out of' column at index 9 with the total number of students in the subject
        x[9] = total_students_in_subject


    final_average = round(total_subject_averages / subject_count, 2) if subject_count > 0 else 0

    total_subject_avg = 0
    total_subject_count = len(subject_avg_of_avgs)

    # Iterate through each subject average and add it to the total
    for subject, avg in subject_avg_of_avgs.items():
        total_subject_avg += avg

    # Calculate the average of all averages
    average_of_all_averages = total_subject_avg / total_subject_count

    # Round the average to two decimal places
    average_of_all_averages = round(average_of_all_averages, 2)

    if final_average >= 90:
        custom_text3[1] = 'Final Grade: A1'
    elif final_average >= 80:
        custom_text3[1] = 'Final Grade: B2'
    elif final_average >= 75:
        custom_text3[1] = 'Final Grade: B3'
    elif final_average >= 70:
        custom_text3[1] = 'Final Grade: C4'
    elif final_average >= 65:
        custom_text3[1] = 'Final Grade: C5'
    elif final_average >= 60:
        custom_text3[1] = 'Final Grade: C6'
    elif final_average >= 50:
        custom_text3[1] = 'Final Grade: P'
    elif final_average < 50:
        custom_text3[1] = 'Final Grade: F'
    else:
        custom_text3[1] = 'Final Grade: NG'

    # Update the custom_text3 list with the final average
    custom_text3[0] = f"Final Ave: {final_average}"
    custom_text2[0] = f"Class Average: {average_of_all_averages}"
    custom_text2[1] = f"Highest Ave. in Class: {highest_average_in_class}"
    custom_text2[2] = f"Lowest Ave. in Class: {lowest_average_in_class}"
    custom_text1[2] = f"No. in Class: {students_in_department.count()}"

    custom_text_paragraphs3 = []
    for text in custom_text3:
        custom_text_paragraph3 = Paragraph(text, custom_text_style_first_line if text == custom_text3[0] else custom_text_style)
        custom_text_paragraphs3.append(custom_text_paragraph3)

    custom_text_paragraphs2 = []
    for text in custom_text2:
        custom_text_paragraph2 = Paragraph(text, custom_text_style_first_line if text == custom_text2[0] else custom_text_style)
        custom_text_paragraphs2.append(custom_text_paragraph2)

    custom_text_paragraphs1 = []
    for text in custom_text1:
        custom_text_paragraph1 = Paragraph(text, custom_text_style_first_line if text == custom_text1[2] else custom_text_style)
        custom_text_paragraphs1.append(custom_text_paragraph1)

    combined_table = Table([[custom_text_paragraphs, custom_text_paragraphs1, custom_text_paragraphs2, custom_text_paragraphs3]], colWidths=[5 * doc.width / 12, 2.2 * doc.width / 12, 3 * doc.width / 12, 1.8 * doc.width / 12])
    combined_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(combined_table)

    # Create the cumulative result table with a header row
    cumulative_result_table = Table(cumulative_result_data, repeatRows=1)

    small_font_size = 8
    # Set table style
    styles = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), small_font_size),  # Set font size for all cells
    ])
    cumulative_result_table.setStyle(styles)

    students_in_department = Student.objects.filter(student__department=student.student.department)

    elements.append(cumulative_result_table)
    styles = getSampleStyleSheet()
    first_line_table = Table([
        [Paragraph("GRADE DETAILS:", styles['Normal']), None, Paragraph("Total No. of Students: " + str(students_in_department.count()), styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])

    # Add the custom table to the elements list
    elements.append(first_line_table)
    # Add the second line of text
    elements.append(Paragraph("[A1 = 90-100, B2 = 80-89, B3 = 75-79, C4 = 70-74, C5 = 65-69, C6 = 60-64, P = 50-59, F9 = 0-49]", styles['Normal']))

    elements.append(Paragraph("SCALE", styles['Heading4']))
    table1 = Table([
        [Paragraph("5 - Excellence Degree of Observable Trait", styles['Normal']), None, Paragraph("4 - Good Level of Observable Trait", styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])
    table2 = Table([
        [Paragraph("3 - Fair But Acceptable Level of Observable Trait", styles['Normal']), None, Paragraph("2 - Poor Level of Observable Trait", styles['Normal'])]
    ], colWidths=[6 * doc.width / 12, 1 * doc.width / 12, 5 * doc.width / 12])

    elements.append(table1)
    elements.append(table2)
    elements.append(Paragraph("1 - No Observable Trait", styles['Normal']))
    elements.append(Spacer(1,6))

    principal_remark = ""
    if final_average >= 50:
        principal_remark = "PROMOTED"
    elif final_average < 50:
        principal_remark = "REPEAT"
    else:
        principal_remark = "None"

    table3 = Table([
        [Paragraph("CLASS TEACHER: " + class_teacher.teacher.get_full_name.upper(), styles['Normal']), None, Paragraph(f"<b>HEAD TEACHER'S REMARK: {principal_remark}</b>", styles['Normal'])]
    ], colWidths=[5 * doc.width / 12, 2 * doc.width / 12, 5 * doc.width / 12])

    elements.append(table3)
    elements.append(Paragraph("CLASS TEACHER'S COMMENT: " + student.comments, styles['Normal']))

    next_term_begins = current_term.next_term_begins
    fifth_table_data = [
        ["NEXT TERM BEGINS: " + str(next_term_begins.strftime("%B %d, %Y"))],
    ]

    fourth_table_data = [
        ["HEAD TEACHER'S SIGN", Image('/home/teymcdgk/NHIS/static/img/head_teacher.png')],
    ]

    fourth_table = Table(fourth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    fifth_table = Table(fifth_table_data, colWidths=[1.5 * inch, 1.5 * inch])
    section2 = [fifth_table, fourth_table]
    elements.append(Table([section2], colWidths=[4 * inch, 4 * inch]))

    doc.build(elements)

    buffer.seek(0)
    return buffer

 
class DepartmentListView(ListView):
    model = Program
    template_name = 'department_list.html'
    context_object_name = 'programs'

# List of users in a specific program (department)
class DepartmentUserListView(ListView):
    model = User
    programs = Program.objects.all()
    template_name = 'department_user_list.html'
    context_object_name = 'users'

    def get_queryset(self):
        # Filter users by the department (program) based on URL parameter (pk)
        program = Program.objects.get(pk=self.kwargs['pk'])
        return User.objects.filter(department=program).order_by('username').filter(is_student=True)
    
    def get_context_data(self, **kwargs):
        # Pass the department (program) as context to the template
        context = super().get_context_data(**kwargs)
        context['program'] = Program.objects.get(pk=self.kwargs['pk'])
        return context
        

@login_required
@admin_required
def import_students_view(request):
    if request.method == 'POST':
        form = ImportStudentsForm(request.POST)
        if form.is_valid():
            source_program = form.cleaned_data['source_program']
            target_program = form.cleaned_data['target_program']
            students = form.cleaned_data['students']

            for student in students:
                # Get the student instance and remove old subjects
                student_instance = Student.objects.get(pk=student.pk)
                
                # Remove subjects related to the old program
                old_subjects = Subject.objects.filter(program=student_instance.student.department)
                TakenSubject.objects.filter(student=student_instance, subject__in=old_subjects).delete()

                # Assign the new program
                student_instance.student.department = target_program
                student_instance.student.save()

                # Register subjects for the new program
                register_default_subjects(student_instance, target_program)

            messages.success(request, f'Successfully imported selected students from {source_program} to {target_program}.')
            return redirect('student_list')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = ImportStudentsForm()

    return render(request, 'accounts/import_students.html', {
        'title': "Import Students | NURUL HUDA SMS",
        'form': form
    })

def register_default_subjects(student_instance, target_program):
    current_term = Term.objects.get(is_current_term=True)
    subjects = Subject.objects.filter(program=target_program, term=current_term)
    
    for subject in subjects:
        # Check if the subject is already registered for the student
        if not TakenSubject.objects.filter(student=student_instance, subject=subject).exists():
            TakenSubject.objects.create(student=student_instance, subject=subject)



@login_required
@admin_required
def get_students_by_program(request, program_id):
    students = Student.objects.filter(student__department=program_id)
    students_list = [{'id': student.id, 'name': student.student.get_full_name} for student in students]
    return JsonResponse({'students': students_list})
    
    

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors


def generate_pdf(request, pk):
    # Get the program/department
    program = Program.objects.get(pk=pk)
    users = User.objects.filter(department=program, is_student=True).order_by('username')

    # Create the HttpResponse object with the PDF headers.
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{program.title}_students_list.pdf"'

    # Create the PDF object, using the response object as its file.
    p = canvas.Canvas(response, pagesize=A4)
    width, height = A4

    # Define the title and header area
    p.setFont("Helvetica-Bold", 18)  # Use the default built-in Helvetica-Bold font
    p.drawCentredString(width / 2, height - 80, "NUURUL HUDA ISLAMIC SCHOOLS")
    
    # Subtitle
    p.setFont("Helvetica", 12)  # Default built-in Helvetica
    p.drawCentredString(width / 2, height - 100, "Motto: LIGHT & GUIDANCE")
    p.drawCentredString(width / 2, height - 115, "Block 15-k, 221 Road, Gwarinpa II Estate, Abuja, F.C.T, Nigeria")

    # Department Title
    p.setFont("Helvetica-Bold", 16)
    p.drawCentredString(width / 2, height - 150, f"Students in {program.title}")

    # Add some spacing
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, height - 180, "S/N")
    p.drawString(100, height - 180, "Admission No.")
    p.drawString(180, height - 180, "Full Name")  # Adjusted Full Name to the left
    p.drawString(380, height - 180, "Email")      # Moved Email to the right

    # Line below the table header
    p.line(50, height - 185, width - 50, height - 185)

    # Draw the user details
    y_position = height - 210
    p.setFont("Helvetica", 10)

    # Table and row styling
    for i, user in enumerate(users, 1):
        full_name = user.get_full_name

        # Break full name if it's too long
        if len(full_name) > 25:
            first_line = full_name[:25]  # First 25 characters for the first line
            second_line = full_name[25:]  # Remaining for the second line
        else:
            first_line = full_name
            second_line = None

        p.drawString(50, y_position, str(i))
        p.drawString(100, y_position, user.username.upper())
        p.drawString(180, y_position, first_line)  # Draw first line of name
        if second_line:
            y_position -= 12  # Move down for the second line if exists
            p.drawString(180, y_position, second_line)  # Draw second line of name

        p.drawString(380, y_position + 12 if second_line else y_position, user.email.lower() if user.email else "N/A")

        # Add a gap between rows
        y_position -= 20

        # Add a new page if the current one is filled
        if y_position < 50:
            p.showPage()
            p.setFont("Helvetica-Bold", 12)
            y_position = height - 100  # Reset position for new page
            p.drawString(50, y_position, "S/N")
            p.drawString(100, y_position, "Admission No.")
            p.drawString(180, y_position, "Full Name")
            p.drawString(380, y_position, "Email")
            y_position -= 30

    # Footer
    p.showPage()
    p.save()

    return response