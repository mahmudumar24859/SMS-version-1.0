from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.generic import CreateView
from django.core.paginator import Paginator
from django.conf import settings
from django.utils.decorators import method_decorator

from accounts.models import User, Student, SectionHead
from app.models import Term
from result.models import TakenSubject
from accounts.decorators import lecturer_required, student_required
from .forms import (
    ProgramForm, SubjectAddForm, SubjectAllocationForm,
    EditSubjectAllocationForm, UploadFormFile, UploadFormVideo
)
from .models import Program, Subject, SubjectAllocation, Upload, UploadVideo


# Program views
# ########################################################
@login_required
def program_view(request):
    # Get the logged-in user
    user = request.user

    # Make sure the user is a sectional head
    if user.is_section_head:
        # Get the sectional head's associated departments
        section_head = get_object_or_404(SectionHead, head=user)
        assigned_departments = section_head.assigned_departments.all()

        # Filter programs to include only those associated with the sectional head
        programs = Program.objects.filter(pk__in=assigned_departments.values_list('pk'))

        program_filter = request.GET.get('program_filter')
        if program_filter:
            programs = programs.filter(title__icontains=program_filter)

        return render(request, 'subject/program_list.html', {
            'title': "Programs | SAGA SMS",
            'programs': programs,
        })

    # If the user is not a sectional head, display all programs
    programs = Program.objects.all()

    program_filter = request.GET.get('program_filter')
    if program_filter:
        programs = programs.filter(title__icontains=program_filter)

    return render(request, 'subject/program_list.html', {
        'title': "Programs | SAGA SMS",
        'programs': programs,
    })



@login_required
@lecturer_required
def program_add(request):
    if request.method == 'POST':
        form = ProgramForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, request.POST.get('title') + ' program has been created.')
            return redirect('programs')
        else:
            messages.error(request, 'Correct the error(S) below.')
    else:
        form = ProgramForm()

    return render(request, 'subject/program_add.html', {
        'title': "Add Program | SAGA SMS",
        'form': form,
    })


@login_required
def program_detail(request, pk):
    program = Program.objects.get(pk=pk)

    if request.user.is_authenticated and request.user.is_section_head:
        section_head = SectionHead.objects.get(head=request.user)
        assigned_departments = section_head.assigned_departments.all()
        subjects = Subject.objects.filter(program__in=assigned_departments, program_id=pk).order_by('-term')
    else:
        subjects = Subject.objects.filter(program_id=pk).order_by('-term')


    return render(request, 'subject/program_single.html', {
        'title': program.title,
        'program': program,
        'subjects': subjects,
    })




@login_required
@lecturer_required
def program_edit(request, pk):
    program = Program.objects.get(pk=pk)

    if request.method == 'POST':
        form = ProgramForm(request.POST, instance=program)
        if form.is_valid():
            form.save()
            messages.success(request, str(request.POST.get('title')) + ' program has been updated.')
            return redirect('programs')
    else:
        form = ProgramForm(instance=program)

    return render(request, 'subject/program_add.html', {
        'title': "Edit Program | SAGA SMS",
        'form': form
    })


@login_required
@lecturer_required
def program_delete(request, pk):
    program = Program.objects.get(pk=pk)
    program.delete()
    messages.success(request, 'Program ' + program.title + ' has been deleted.')

    return redirect('programs')
# ########################################################


# Subject views
# ########################################################
@login_required
def subject_single(request, slug):
    subject = Subject.objects.get(slug=slug)
    files = Upload.objects.filter(subject__slug=slug)
    videos = UploadVideo.objects.filter(subject__slug=slug)
    teachers = SubjectAllocation.objects.filter(subjects__pk=subject.id)

    return render(request, 'subject/subject_single.html', {
        'title': subject.title,
        'subject': subject,
        'files': files,
        'videos': videos,
        'teachers': teachers,
        'media_url': settings.MEDIA_ROOT,
    }, )


@login_required
@lecturer_required
def subject_add(request, pk):
    users = User.objects.all()
    if request.method == 'POST':
        form = SubjectAddForm(request.POST)
        subject_name = request.POST.get('title')
        subject_code = request.POST.get('code')
        if form.is_valid():
            form.save()
            messages.success(request, (subject_name + '(' + subject_code + ')' + ' has been created.'))
            return redirect('program_detail', pk=request.POST.get('program'))
        else:
            messages.error(request, 'Correct the error(s) below.')
    else:
        form = SubjectAddForm(initial={'program': Program.objects.get(pk=pk)})

    return render(request, 'subject/subject_add.html', {
        'title': "Add Subject | SAGA SMS",
        'form': form, 'program': pk, 'users': users
    }, )


@login_required
@lecturer_required
def subject_edit(request, slug):
    subject = get_object_or_404(Subject, slug=slug)
    if request.method == 'POST':
        form = SubjectAddForm(request.POST, instance=subject)
        subject_name = request.POST.get('title')
        subject_code = request.POST.get('code')
        if form.is_valid():
            form.save()
            messages.success(request, (subject_name + '(' + subject_code + ')' + ' has been updated.'))
            return redirect('program_detail', pk=request.POST.get('program'))
        else:
            messages.error(request, 'Correct the error(s) below.')
    else:
        form = SubjectAddForm(instance=subject)

    return render(request, 'subject/subject_add.html', {
        'title': "Edit Subject | SAGA SMS",
        'form': form
    }, )


@login_required
@lecturer_required
def subject_delete(request, slug):
    subject = Subject.objects.get(slug=slug)
    subject.delete()
    messages.success(request, 'Subject ' + subject.title + ' has been deleted.')

    return redirect('program_detail', pk=subject.program.id)
# ########################################################


# Subject Allocation
# ########################################################
@method_decorator([login_required], name='dispatch')
class SubjectAllocationFormView(CreateView):
    form_class = SubjectAllocationForm
    template_name = 'subject/subject_allocation_form.html'

    def get_form_kwargs(self):
        kwargs = super(SubjectAllocationFormView, self).get_form_kwargs()
        kwargs['user'] = self.request.user
        kwargs['current_term'] = self.get_current_term()
        return kwargs

    def get_current_term(self):
        current_term = get_object_or_404(Term, is_current_term=True)
        return current_term

    def form_valid(self, form):
        # if a staff has been allocated a subject before update it else create new
        teacher = form.cleaned_data['teacher']
        selected_subjects = form.cleaned_data['subjects']
        subjects = ()
        for subject in selected_subjects:
            subjects += (subject.pk,)

        try:
            a = SubjectAllocation.objects.get(teacher=teacher)
        except:
            a = SubjectAllocation.objects.create(teacher=teacher)
        for i in range(0, selected_subjects.count()):
            a.subjects.add(subjects[i])
            a.save()
        return redirect('subject_allocation_view')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "Assign Subject | SAGA SMS"
        return context


@login_required
def subject_allocation_view(request):
    allocated_subjects = SubjectAllocation.objects.all()
    return render(request, 'subject/subject_allocation_view.html', {
        'title': "Subject Allocations | SAGA SMS",
        "allocated_subjects": allocated_subjects
    })


@login_required
@lecturer_required
def edit_allocated_subject(request, pk):
    allocated = get_object_or_404(SubjectAllocation, pk=pk)
    if request.method == 'POST':
        form = EditSubjectAllocationForm(request.POST, instance=allocated)
        if form.is_valid():
            form.save()
            messages.success(request, 'Subject allocation has been updated.')
            return redirect('subject_allocation_view')
    else:
        form = EditSubjectAllocationForm(instance=allocated)

    return render(request, 'subject/subject_allocation_form.html', {
        'title': "Edit Subject Allocated | SAGA SMS",
        'form': form, 'allocated': pk
    })


@login_required
@lecturer_required
def deallocate_subject(request, pk):
    subject = SubjectAllocation.objects.get(pk=pk)
    subject.delete()
    messages.success(request, 'successfully deallocate!')
    return redirect("subject_allocation_view")
# ########################################################


# File Upload views
# ########################################################
@login_required
@lecturer_required
def handle_file_upload(request, slug):
    subject = Subject.objects.get(slug=slug)
    if request.method == 'POST':
        form = UploadFormFile(request.POST, request.FILES, {'subject': subject})
        if form.is_valid():
            form.save()
            messages.success(request, (request.POST.get('title') + ' has been uploaded.'))
            return redirect('subject_detail', slug=slug)
    else:
        form = UploadFormFile()
    return render(request, 'upload/upload_file_form.html', {
        'title': "File Upload | SAGA SMS",
        'form': form, 'subject': subject
    })


@login_required
@lecturer_required
def handle_file_edit(request, slug, file_id):
    subject = Subject.objects.get(slug=slug)
    instance = Upload.objects.get(pk=file_id)
    if request.method == 'POST':
        form = UploadFormFile(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, (request.POST.get('title') + ' has been updated.'))
            return redirect('subject_detail', slug=slug)
    else:
        form = UploadFormFile(instance=instance)

    return render(request, 'upload/upload_file_form.html', {
        'title': instance.title,
        'form': form, 'subject': subject})


def handle_file_delete(request, slug, file_id):
    file = Upload.objects.get(pk=file_id)
    file.delete()

    messages.success(request, (file.title + ' has been deleted.'))
    return redirect('subject_detail', slug=slug)


# Video Upload views
# ########################################################
@login_required
@lecturer_required
def handle_video_upload(request, slug):
    subject = Subject.objects.get(slug=slug)
    if request.method == 'POST':
        form = UploadFormVideo(request.POST, request.FILES, {'subject': subject})
        if form.is_valid():
            form.save()
            messages.success(request, (request.POST.get('title') + ' has been uploaded.'))
            return redirect('subject_detail', slug=slug)
    else:
        form = UploadFormVideo()
    return render(request, 'upload/upload_video_form.html', {
        'title': "Video Upload | SAGA SMS",
        'form': form, 'subject': subject
    })


@login_required
# @lecturer_required
def handle_video_single(request, slug, video_slug):
    subject = get_object_or_404(Subject, slug=slug)
    video = get_object_or_404(UploadVideo, slug=video_slug)
    return render(request, 'upload/video_single.html', {'video': video})


@login_required
@lecturer_required
def handle_video_edit(request, slug, video_slug):
    subject = Subject.objects.get(slug=slug)
    instance = UploadVideo.objects.get(slug=video_slug)
    if request.method == 'POST':
        form = UploadFormVideo(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, (request.POST.get('title') + ' has been updated.'))
            return redirect('subject_detail', slug=slug)
    else:
        form = UploadFormVideo(instance=instance)

    return render(request, 'upload/upload_video_form.html', {
        'title': instance.title,
        'form': form, 'subject': subject})


def handle_video_delete(request, slug, video_slug):
    video = get_object_or_404(UploadVideo, slug=video_slug)
    video.delete()

    messages.success(request, (video.title + ' has been deleted.'))
    return redirect('subject_detail', slug=slug)
# ########################################################


# Subject Registration
# ########################################################
@login_required
@student_required
def subject_registration(request):
    if request.method == 'POST':
        ids = ()
        data = request.POST.copy()
        data.pop('csrfmiddlewaretoken', None)  # remove csrf_token
        for key in data.keys():
            ids = ids + (str(key),)
        for s in range(0, len(ids)):
            student = Student.objects.get(student__pk=request.user.id)
            subject = Subject.objects.get(pk=ids[s])
            obj = TakenSubject.objects.create(student=student, subject=subject)
            obj.save()
            messages.success(request, 'Subjects Registered Successfully!')
        return redirect('subject_registration')
    else:
        student = get_object_or_404(Student, student__id=request.user.id)
        taken_subjects = TakenSubject.objects.filter(
            student__student__id=request.user.id)
        t = ()
        for i in taken_subjects:
            t += (i.subject.pk,)
        current_term = Term.objects.get(is_current_term=True)

        subjects = Subject.objects.filter(
            program__pk=student.student.department.id,
            term=current_term).exclude(id__in=t)
        all_subjects = Subject.objects.filter(program__pk=student.student.department.id)

        no_subject_is_registered = False  # Check if no subject is registered
        all_subjects_are_registered = False

        registered_subjects = Subject.objects.filter(id__in=t)
        if registered_subjects.count() == 0:  # Check if number of registered subjects is 0
            no_subject_is_registered = True

        if registered_subjects.count() == all_subjects.count():
            all_subjects_are_registered = True


        context = {
            "is_calender_on": True,
            "all_subjects_are_registered": all_subjects_are_registered,
            "no_subject_is_registered": no_subject_is_registered,
            "current_term": current_term,
            "subjects": subjects,
            "registered_subjects": registered_subjects,
            "student": student,
        }
        return render(request, 'subject/subject_registration.html', context)


@login_required
@student_required
def subject_drop(request):
    if request.method == 'POST':
        ids = ()
        data = request.POST.copy()
        data.pop('csrfmiddlewaretoken', None)  # remove csrf_token
        for key in data.keys():
            ids = ids + (str(key),)
        for s in range(0, len(ids)):
            student = Student.objects.get(student__pk=request.user.id)
            subject = Subject.objects.get(pk=ids[s])
            obj = TakenSubject.objects.get(student=student, subject=subject)
            obj.delete()
            messages.success(request, 'Successfully Dropped!')
        return redirect('subject_registration')
# ########################################################


@login_required
def user_subject_list(request):
    if request.user.is_lecturer:
        subjects = Subject.objects.filter(allocated_subject__teacher__pk=request.user.id)

        return render(request, 'subject/user_subject_list.html', {'subjects': subjects})

    elif request.user.is_student:
        student = Student.objects.get(student__pk=request.user.id)
        taken_subjects = TakenSubject.objects.filter(student__student__id=student.student.id)
        subjects = Subject.objects.filter(program__pk=student.student.department.id)

        return render(request, 'subject/user_subject_list.html', {
            'student': student,
            'taken_subjects': taken_subjects,
            'subjects': subjects
        })

    else:
        return render(request, 'subject/user_subject_list.html')



def register_all_subjects(request):
    if request.method == 'POST':
        program_id = request.POST.get('program')
        if not program_id:
            messages.error(request, 'Please select a class.')
            return redirect('register_all_subjects')

        program = get_object_or_404(Program, pk=program_id)
        current_term = Term.objects.get(is_current_term=True)
        subjects = Subject.objects.filter(program=program, term=current_term)
        students = Student.objects.filter(student__department=program)

        if not subjects.exists():
            messages.error(request, f'No subjects found for the selected class in the current term.')
            return redirect('register_all_subjects')

        for student in students:
            for subject in subjects:
                TakenSubject.objects.get_or_create(student=student, subject=subject)

        messages.success(request, f'All subjects for {program} have been successfully registered for all students.')
        return redirect('register_all_subjects')

    programs = Program.objects.all()
    return render(request, 'subject/register_all_subjects.html', {'programs': programs})

def deregister_all_subjects(request):
    if request.method == 'POST':
        program_id = request.POST.get('program')
        if not program_id:
            messages.error(request, 'Please select a class.')
            return redirect('deregister_all_subjects')

        program = get_object_or_404(Program, pk=program_id)
        current_term = Term.objects.get(is_current_term=True)
        subjects = Subject.objects.all()
        students = Student.objects.filter(student__department=program)

        if not subjects.exists():
            messages.error(request, f'No subjects found for the selected class in the current term.')
            return redirect('deregister_all_subjects')

        for student in students:
            for subject in subjects:
                TakenSubject.objects.filter(student=student, subject=subject).delete()

        messages.success(request, f'All subjects for {program} have been successfully de-registered for all students.')
        return redirect('deregister_all_subjects')

    programs = Program.objects.all()
    return render(request, 'subject/deregister_all_subjects.html', {'programs': programs})