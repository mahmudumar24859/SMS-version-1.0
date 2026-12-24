from django.shortcuts import render, get_object_or_404
from django.contrib import messages
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.conf import settings
from django.contrib.auth.decorators import login_required
from accounts.models import Student
from app.models import Session, Term
from course.models import Subject
from accounts.decorators import lecturer_required, student_required
from .models import TakenSubject, Result
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY,TA_LEFT,TA_CENTER,TA_RIGHT
from reportlab.lib.units import inch
from reportlab.lib import colors

cm = 2.54


@login_required
@lecturer_required
def add_score(request):
    """
    Shows a page where a lecturer will select a subject allocated to him for score entry.
    in a specific term and session

    """
    current_session = Session.objects.get(is_current_session=True)
    current_term = get_object_or_404(Term, is_current_term=True, session=current_session)
    subjects = Subject.objects.filter(allocated_subject__teacher__pk=request.user.id).filter(term=current_term)
    context = {
        "current_session": current_session,
        "current_term": current_term,
        "subjects": subjects,
    }
    return render(request, 'result/add_score.html', context)


@login_required
@lecturer_required
def add_score_for(request, id):
    """
    Shows a page where a lecturer will add score for students that are taking subjects allocated to him
    in a specific term and session
    """
    current_session = Session.objects.get(is_current_session=True)
    current_term = get_object_or_404(Term, is_current_term=True, session=current_session)
    if request.method == 'GET':
        subjects = Subject.objects.filter(allocated_subject__teacher__pk=request.user.id).filter(
            term=current_term)
        subject = Subject.objects.get(pk=id)
        students = TakenSubject.objects.filter(
            subject__allocated_subject__teacher__pk=request.user.id).filter(
            subject__id=id).filter(subject__term=current_term).order_by('student__student__username')
        context = {
            "title": "Submit Score | SAGA SMS",
            "subjects": subjects,
            "subject": subject,
            "students": students,
            "current_session": current_session,
            "current_term": current_term,
        }
        return render(request, 'result/add_score_for.html', context)

    if request.method == 'POST':
        ids = ()
        data = request.POST.copy()
        data.pop('csrfmiddlewaretoken', None)  # remove csrf_token
        for key in data.keys():
            ids = ids + (str(key),)  # gather all the all students id (i.e the keys) in a tuple
        for s in range(0, len(ids)):  # iterate over the list of student ids gathered above
            student = TakenSubject.objects.get(id=ids[s])
            subjects = Subject.objects.filter(program__pk=student.student.student.department.id).filter(
                term=current_term)  # all subjects of a specific level in current term
            score = data.getlist(ids[s])  # get list of score for current student in the loop
            c_a = score[0]  # subscript the list to get the fisrt value > ca score
            exam = score[1]
            obj = TakenSubject.objects.get(pk=ids[s])  # get the current student data
            obj.c_a = c_a  # set current student assignment score
            obj.exam = exam  # set current student final_exam score

            obj.total = obj.get_total(c_a=c_a, exam=exam)
            obj.grade = obj.get_grade(total=obj.total)

            obj.comment = obj.get_comment(grade=obj.grade)
            obj.save()
        result = TakenSubject.objects.filter(subject__pk=id)
        results = []

        for student in result:
            results.append({
                'id': student.student.student.username.upper(),
                'name':student.student.student.get_full_name.capitalize(),
                'total': student.total,
                'comment': student.comment,
                'grade': student.grade,
                'position': student.position
            })

        sorted_result = sorted(results, key=lambda x:x['total'], reverse=True)


        pos = 1
        for student in sorted_result:
            same_p = False
            if student['total']==sorted_result[pos-2]['total'] and pos !=1:
                pos-=1
                same_p = True
            student ['position'] = pos
            if same_p:
                pos+=2
            else:
                pos+=1
        et = 0
        for s in range(0, len(ids)):  # iterate over the list of student ids gathered above
            student = TakenSubject.objects.get(id=ids[s])
            obj = TakenSubject.objects.get(pk=ids[s])  # get the current student data
            for i in sorted_result:
                if obj.student.student.username.capitalize() == i['id'].capitalize():
                    obj.position = i['position']
            obj.save()
            et+=1

        messages.success(request, 'Successfully Recorded! ')
        return HttpResponseRedirect(reverse_lazy('add_score_for', kwargs={'id': id}))
    return HttpResponseRedirect(reverse_lazy('add_score_for', kwargs={'id': id}))


@login_required
@student_required
def grade_result(request):
    student = Student.objects.get(student__pk=request.user.id)
    subjects = TakenSubject.objects.filter(student__student__pk=request.user.id)
    results = Result.objects.filter(student__student__pk=request.user.id)

    result_set = set()

    for result in results:
        result_set.add(result.session)

    sorted_result = sorted(result_set)

    context = {
        "subjects": subjects,
        "results": results,
        "sorted_result": sorted_result,
        "student": student,
    }

    return render(request, 'result/grade_results.html', context)


@login_required
@student_required
def assessment_result(request):
    student = Student.objects.get(student__pk=request.user.id)
    subjects = TakenSubject.objects.filter(student__student__pk=request.user.id)
    result = Result.objects.filter(student__student__pk=request.user.id)

    context = {
        "subjects": subjects,
        "result": result,
        "student": student,
    }

    return render(request, 'result/assessment_results.html', context)


@login_required
@lecturer_required
def result_sheet_pdf_view(request, id):
    current_term = Term.objects.get(is_current_term=True)
    current_session = Session.objects.get(is_current_session=True)
    result = TakenSubject.objects.filter(subject__pk=id)
    subject = get_object_or_404(Subject, id=id)
    no_of_pass = TakenSubject.objects.filter(subject__pk=id, comment="PASS").count()
    no_of_fail = TakenSubject.objects.filter(subject__pk=id, comment="FAIL").count()
    fname = str(current_term) + '_term_' + str(current_session) + '_' + str(subject) + '_resultSheet.pdf'
    fname = fname.replace("/", "-")
    flocation = settings.MEDIA_ROOT + "/result_sheet/" + fname

    doc = SimpleDocTemplate(flocation, rightMargin=0, leftMargin=6.5 * cm, topMargin=0.3 * cm, bottomMargin=0)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle( name="ParagraphTitle", fontSize=11, fontName="FreeSansBold"))
    Story = [Spacer(1,.2)]
    style = styles["Normal"]
    print("\nsettings.MEDIA_ROOT", settings.MEDIA_ROOT)
    print("\nsettings.STATICFILES_DIRS[0]", settings.STATICFILES_DIRS[0])
    logo = settings.STATICFILES_DIRS[0] + "/img/saga.jpg"
    im = Image(logo, 1*inch, 1*inch)
    im.__setattr__("_offs_x", -200)
    im.__setattr__("_offs_y", -45)
    Story.append(im)

    style = getSampleStyleSheet()
    normal = style["Normal"]
    normal.alignment = TA_CENTER
    normal.fontName = "Helvetica"
    normal.fontSize = 12
    normal.leading = 15
    title = "<b> SHIEKH ABUBAKAR GUMMI ACADEMY</b>"
    title = Paragraph(title.upper(), normal)
    Story.append(title)
    Story.append(Spacer(1,0.1*inch))

    style = getSampleStyleSheet()
    normal = style["Normal"]
    normal.alignment = TA_CENTER
    normal.fontName = "Helvetica"
    normal.fontSize = 12
    normal.leading = 15
    title = "<b> "+str(current_term) + " Term " + str(current_session) + " Result Sheet</b>"
    title = Paragraph(title.upper(), normal)
    Story.append(title)
    Story.append(Spacer(1,0.1*inch))

    style = getSampleStyleSheet()
    normal = style["Normal"]
    normal.alignment = TA_CENTER
    normal.fontName = "Helvetica"
    normal.fontSize = 10
    normal.leading = 15
    title = "<b>Subject Teacher: " + request.user.get_full_name + "</b>"
    title = Paragraph(title.upper(), normal)
    Story.append(title)
    Story.append(Spacer(1,0.1*inch))

    normal = style["Normal"]
    normal.alignment = TA_CENTER
    normal.fontName = "Helvetica"
    normal.fontSize = 10
    normal.leading = 15
    title = "<b>Subject: </b>" + str(subject)
    title = Paragraph(title.upper(), normal)
    Story.append(title)
    Story.append(Spacer(1,0.1*inch))

    normal = style["Normal"]
    normal.alignment = TA_CENTER
    normal.fontName = "Helvetica"
    normal.fontSize = 10
    normal.leading = 15
    level = result.filter(subject_id=id).first()
    title = "<b>Class: </b>" + str(subject.program)
    title = Paragraph(title.upper(), normal)
    Story.append(title)
    Story.append(Spacer(1,.6*inch))

    elements = []
    count = 0
    header = [('S/N', 'ADMIN NO.', 'FULL NAME', 'TOTAL', 'GRADE', 'COMMENT', 'POSITION')]

    table_header = Table(header, [inch], [0.5*inch])
    table_header.setStyle(
        TableStyle([
            ('BACKGROUND',(0,0),(-1,-1),colors.black),
            ('TEXTCOLOR',(1,0),(-1,-1),colors.white),
            ('TEXTCOLOR',(0,0),(0,0),colors.cyan),
            ('ALIGN',(0,0),(-1,-1),'CENTER'),
            ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
            ('BOX',(0,0),(-1,-1),1,colors.black),
            ]))
    Story.append(table_header)

    results = []

    for student in result:
        results.append({
            'id': student.student.student.username.upper(),
            'name':student.student.student.get_full_name.upper(),
            'total': student.total,
            'comment': student.comment,
            'grade': student.grade,
            'position': student.position
        })

    # sorted_result = sorted(results, key=lambda x:x['total'], reverse=True)

    # pos = 1
    for student in results:
        # same_p = False
        # if student['total']==sorted_result[pos-2]['total'] and pos !=1:
        #     pos-=1
        #     print(student,"yes")
        #     same_p = True
        data = [(count+1, student['id'], Paragraph(student['name'], styles['Normal']),
        student['total'], student['grade'], student['comment'],student['position'])]
        color = colors.black
        if student['grade'] == 'F':
            color = colors.red
        count += 1

        t_body = Table(data, colWidths=[inch])
        t_body.setStyle(
            TableStyle([
                ('INNERGRID', (0,0), (-1,-1), 0.05, colors.black),
                ('BOX', (0,0), (-1,-1), 0.1, colors.black),
                ]))
        Story.append(t_body)

        # if same_p:
        #     pos+=2
        # else:
        # pos+=1

    Story.append(Spacer(1,1*inch))
    style_right = ParagraphStyle(name='right', parent=styles['Normal'], alignment=TA_RIGHT)
    tbl_data = [
    [Paragraph("<b>Date:</b>_____________________________", styles["Normal"])],
    [Paragraph("<b>Siganture / Stamp:</b> _____________________________", styles["Normal"])]]
    tbl = Table(tbl_data)
    Story.append(tbl)

    doc.build(Story)

    fs = FileSystemStorage(settings.MEDIA_ROOT + "/result_sheet")
    with fs.open(fname) as pdf:
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = 'inline; filename=' + fname + ''
        return response
    return response


@login_required
@student_required
def subject_registration_form(request):
    current_session = Session.objects.get(is_current_session=True)
    subjects = TakenSubject.objects.filter(student__student__id=request.user.id)
    fname = request.user.username + '.pdf'
    fname = fname.replace("/", "-")
    flocation = settings.MEDIA_ROOT + "/registration_form/" + fname
    doc = SimpleDocTemplate(flocation, rightMargin=15, leftMargin=15, topMargin=0, bottomMargin=0)
    styles = getSampleStyleSheet()

    Story = [Spacer(1,0.5)]
    Story.append(Spacer(1,0.4*inch))
    style = styles["Normal"]

    style = getSampleStyleSheet()
    normal = style["Normal"]
    normal.alignment = TA_CENTER
    normal.fontName = "Helvetica"
    normal.fontSize = 12
    normal.leading = 18
    title = "<b>SHEIKH ABUBAKAR GUMMI ACADEMY, ABUJA</b>"
    title = Paragraph(title.upper(), normal)
    Story.append(title)
    style = getSampleStyleSheet()

    school = style["Normal"]
    school.alignment = TA_CENTER
    school.fontName = "Helvetica"
    school.fontSize = 10
    school.leading = 18
    school_title = "<b>PRIMARY SCHOOL SECTION</b>"
    school_title = Paragraph(school_title.upper(), school)
    Story.append(school_title)

    style = getSampleStyleSheet()
    Story.append(Spacer(1,0.1*inch))
    department = style["Normal"]
    department.alignment = TA_CENTER
    department.fontName = "Helvetica"
    department.fontSize = 9
    department.leading = 18
    department_title = "<b>PRIMARY SCHOOL SECTION</b>"
    department_title = Paragraph(department_title, department)
    Story.append(department_title)
    Story.append(Spacer(1,.3*inch))

    title = "<b><u>STUDENT SUBJECT REGISTRATION FORM</u></b>"
    title = Paragraph(title.upper(), normal)
    Story.append(title)
    student = Student.objects.get(student__pk=request.user.id)

    style_right = ParagraphStyle(name='right', parent=styles['Normal'])
    tbl_data = [
        [Paragraph("<b>Registration Number : " + request.user.username.upper() + "</b>", styles["Normal"])],
        [Paragraph("<b>Name : " + request.user.get_full_name.upper() + "</b>", styles["Normal"])],
        [Paragraph("<b>Session : " + current_session.session.upper() + "</b>", styles["Normal"]), Paragraph("<b>Level: " + str(student.student.department) + "</b>", styles["Normal"])
        ]]
    tbl = Table(tbl_data)
    Story.append(tbl)
    Story.append(Spacer(1, 0.6*inch))

    style = getSampleStyleSheet()
    term = style["Normal"]
    term.alignment = TA_LEFT
    term.fontName = "Helvetica"
    term.fontSize = 9
    term.leading = 18
    term_title = "<b>FIRST TERM</b>"
    term_title = Paragraph(term_title, term)
    Story.append(term_title)

    elements = []

    # FIRST TERM
    count = 0
    header = [('S/No', 'Subject Code', 'Term Title')]
    table_header = Table(header,1*[1.4*inch], 1*[0.5*inch])
    table_header.setStyle(
        TableStyle([
                ('ALIGN',(-2,-2), (-2,-2),'LEFT'),
                ('VALIGN',(-2,-2), (-2,-2),'LEFT'),
                ('ALIGN',(1,0), (1,0),'LEFT'),
                ('VALIGN',(1,0), (1,0),'MIDDLE'),
                ('ALIGN',(0,0), (0,0),'LEFT'),
                ('VALIGN',(0,0), (0,0),'LEFT'),
                ('ALIGN',(-4,0), (-4,0),'LEFT'),
                ('VALIGN',(-4,0), (-4,0),'LEFT'),
                ('ALIGN',(-3,0), (-3,0),'LEFT'),
                ('VALIGN',(-3,0), (-3,0),'MIDDLE'),
                ('TEXTCOLOR',(0,-1),(-1,-1),colors.black),
                ('INNERGRID', (0,0), (-1,-1), 0.25, colors.black),
                ('BOX', (0,0), (-1,-1), 0.25, colors.black),
            ]))
    Story.append(table_header)

    for subject in subjects:
        if subject.subject.term == "First":
            data = [(count+1, subject.subject.code.upper(), Paragraph(subject.subject.title, style['Normal']))]
            color = colors.black
            count += 1
            table_body=Table(data,1*[1.4*inch], 1*[0.3*inch])
            table_body.setStyle(
                TableStyle([
                    ('ALIGN',(-2,-2), (-2,-2),'LEFT'),
                    ('ALIGN',(1,0), (1,0),'LEFT'),
                    ('ALIGN',(0,0), (0,0),'LEFT'),
                    ('ALIGN',(-4,0), (-4,0),'LEFT'),
                    ('TEXTCOLOR',(0,-1),(-1,-1),colors.black),
                    ('INNERGRID', (0,0), (-1,-1), 0.25, colors.black),
                    ('BOX', (0,0), (-1,-1), 0.25, colors.black),
                    ]))
            Story.append(table_body)

    style = getSampleStyleSheet()
    term = style["Normal"]
    term.alignment = TA_LEFT
    term.fontName = "Helvetica"
    term.fontSize = 8
    term.leading = 18


    # FIRST TERM ENDS HERE
    Story.append(Spacer(1, 0.6*inch))

    style = getSampleStyleSheet()
    term = style["Normal"]
    term.alignment = TA_LEFT
    term.fontName = "Helvetica"
    term.fontSize = 9
    term.leading = 18
    term_title = "<b>SECOND TERM</b>"
    term_title = Paragraph(term_title, term)
    Story.append(term_title)
    # SECOND TERM
    count = 0
    header = [('S/No', 'Subject Code', 'Subject Title')]
    table_header = Table(header,1*[1.4*inch], 1*[0.5*inch])
    table_header.setStyle(
        TableStyle([
                ('ALIGN',(-2,-2), (-2,-2),'CENTER'),
                ('VALIGN',(-2,-2), (-2,-2),'MIDDLE'),
                ('ALIGN',(1,0), (1,0),'CENTER'),
                ('VALIGN',(1,0), (1,0),'MIDDLE'),
                ('ALIGN',(0,0), (0,0),'CENTER'),
                ('VALIGN',(0,0), (0,0),'MIDDLE'),
                ('ALIGN',(-4,0), (-4,0),'LEFT'),
                ('VALIGN',(-4,0), (-4,0),'MIDDLE'),
                ('ALIGN',(-3,0), (-3,0),'LEFT'),
                ('VALIGN',(-3,0), (-3,0),'MIDDLE'),
                ('TEXTCOLOR',(0,-1),(-1,-1),colors.black),
                ('INNERGRID', (0,0), (-1,-1), 0.25, colors.black),
                ('BOX', (0,0), (-1,-1), 0.25, colors.black),
            ]))
    Story.append(table_header)

    for subject in subjects:
        if subject.subject.term == "Second":
            data = [(count+1, subject.subject.code.upper(), Paragraph(subject.subject.title, style['Normal']))]
            color = colors.black
            count += 1
            table_body=Table(data,1*[1.4*inch], 1*[0.3*inch])
            table_body.setStyle(
                TableStyle([
                    ('ALIGN',(-2,-2), (-2,-2),'CENTER'),
                    ('ALIGN',(1,0), (1,0),'CENTER'),
                    ('ALIGN',(0,0), (0,0),'CENTER'),
                    ('ALIGN',(-4,0), (-4,0),'LEFT'),
                    ('TEXTCOLOR',(0,-1),(-1,-1),colors.black),
                    ('INNERGRID', (0,0), (-1,-1), 0.25, colors.black),
                    ('BOX', (0,0), (-1,-1), 0.25, colors.black),
                    ]))
            Story.append(table_body)

    style = getSampleStyleSheet()
    term = style["Normal"]
    term.alignment = TA_LEFT
    term.fontName = "Helvetica"
    term.fontSize = 8
    term.leading = 18

    Story.append(Spacer(1, 0.6*inch))

    style = getSampleStyleSheet()
    term = style["Normal"]
    term.alignment = TA_LEFT
    term.fontName = "Helvetica"
    term.fontSize = 9
    term.leading = 18
    term_title = "<b>THIRD TERM</b>"
    term_title = Paragraph(term_title, term)
    Story.append(term_title)
    # THIRD TERM
    count = 0
    header = [('S/No', 'Subject Code', 'Subject Title')]
    table_header = Table(header,1*[1.4*inch], 1*[0.5*inch])
    table_header.setStyle(
        TableStyle([
                ('ALIGN',(-2,-2), (-2,-2),'CENTER'),
                ('VALIGN',(-2,-2), (-2,-2),'MIDDLE'),
                ('ALIGN',(1,0), (1,0),'CENTER'),
                ('VALIGN',(1,0), (1,0),'MIDDLE'),
                ('ALIGN',(0,0), (0,0),'CENTER'),
                ('VALIGN',(0,0), (0,0),'MIDDLE'),
                ('ALIGN',(-4,0), (-4,0),'LEFT'),
                ('VALIGN',(-4,0), (-4,0),'MIDDLE'),
                ('ALIGN',(-3,0), (-3,0),'LEFT'),
                ('VALIGN',(-3,0), (-3,0),'MIDDLE'),
                ('TEXTCOLOR',(0,-1),(-1,-1),colors.black),
                ('INNERGRID', (0,0), (-1,-1), 0.25, colors.black),
                ('BOX', (0,0), (-1,-1), 0.25, colors.black),
            ]))
    Story.append(table_header)

    for subject in subjects:
        if subject.subject.term == "Third":
            data = [(count+1, subject.subject.code.upper(), Paragraph(subject.subject.title, style['Normal']))]
            color = colors.black
            count += 1
            table_body=Table(data,1*[1.4*inch], 1*[0.3*inch])
            table_body.setStyle(
                TableStyle([
                    ('ALIGN',(-2,-2), (-2,-2),'CENTER'),
                    ('ALIGN',(1,0), (1,0),'CENTER'),
                    ('ALIGN',(0,0), (0,0),'CENTER'),
                    ('ALIGN',(-4,0), (-4,0),'LEFT'),
                    ('TEXTCOLOR',(0,-1),(-1,-1),colors.black),
                    ('INNERGRID', (0,0), (-1,-1), 0.25, colors.black),
                    ('BOX', (0,0), (-1,-1), 0.25, colors.black),
                    ]))
            Story.append(table_body)

    style = getSampleStyleSheet()
    term = style["Normal"]
    term.alignment = TA_LEFT
    term.fontName = "Helvetica"
    term.fontSize = 8
    term.leading = 18


    Story.append(Spacer(1, 2))
    style = getSampleStyleSheet()
    certification = style["Normal"]
    certification.alignment = TA_JUSTIFY
    certification.fontName = "Helvetica"
    certification.fontSize = 8
    certification.leading = 18
    student = Student.objects.get(student__pk=request.user.id)
    certification_text = "CERTIFICATION OF REGISTRATION: I certify that <b>" + str(request.user.get_full_name.upper()) + "</b>\
    has been duly registered for the <b>" + str(student.student.department) + " level </b> of study in the department\
    of COMPUTER SICENCE & ENGINEERING and that the subjects  registered are as approved by the School Management"
    certification_text = Paragraph(certification_text, certification)
    Story.append(certification_text)

    # FIRST TERM ENDS HERE

    logo = settings.STATICFILES_DIRS[0] + "/img/logo.png"
    im_logo = Image(logo, 1*inch, 1*inch)
    im_logo.__setattr__("_offs_x", -218)
    im_logo.__setattr__("_offs_y", 480)
    Story.append(im_logo)

    picture =  settings.BASE_DIR + request.user.get_picture()
    im = Image(picture, 1.0*inch, 1.0*inch)
    im.__setattr__("_offs_x", 218)
    im.__setattr__("_offs_y", 550)
    Story.append(im)

    doc.build(Story)
    fs = FileSystemStorage(settings.MEDIA_ROOT + "/registration_form")
    with fs.open(fname) as pdf:
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = 'inline; filename='+fname+''
        return response
    return response
