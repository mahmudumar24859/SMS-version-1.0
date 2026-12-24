from django.db import models
from django.urls import reverse

from accounts.models import Student
from course.models import Subject

YEARS = (
        (1, '1'),
        (2, '2'),
        (3, '3'),
        (4, '4'),
        (4, '5'),
        (4, '6'),
    )

BACHLOAR_DEGREE = "Bachloar"
MASTER_DEGREE = "Master"

LEVEL = (
    (BACHLOAR_DEGREE, "Bachloar Degree"),
    (MASTER_DEGREE, "Master Degree"),
)

FIRST = "First"
SECOND = "Second"
THIRD = "Third"

TERM = (
    (FIRST, "First"),
    (SECOND, "Second"),
    (THIRD, "Third"),
)

A1 = "A1"
B2 = "B2"
B3 = "B3"
C4 = "C4"
C5 = "C5"
C6 = "C6"
P = "P"
F9 = "F9"
NG = "NG"

GRADE = (
        (A1, "A1"),
        (B2, "B2"),
        (B3, "B3"),
        (C4, "C4"),
        (C5, "C5"),
        (C6, "C6"),
        (P, "P"),
        (F9, "F9"),
        (NG, "NG"),
)

Distinction = "Distinction"
Excellent = "Excellent"
Very_Good = "Very Good"
Credit = "Credit"
Pass = "Pass"
Fail = "Fail"

COMMENT = (
    (Distinction, "Distinction"),
    (Excellent, "Excellent"),
    (Very_Good, "Very Good"),
    (Credit, "Credit"),
    (Pass, "Pass"),
    (Fail, "Fail"),
)


class TakenSubjectManager(models.Manager):
    def new_or_get(self, request):
        cart_id = request.session.get("cart_id", None)
        qs = self.get_queryset().filter(id=cart_id)
        if qs.count() == 1:
            new_obj = False
            cart_obj = qs.first()
            if request.user.is_authenticated() and cart_obj.user is None:
                cart_obj.user = request.user
                cart_obj.save()
        else:
            # cart_obj = Cart.objects.new(user=request.user)
            new_obj = True
            request.session['cart_id'] = cart_obj.id
        return cart_obj, new_obj

    def new(self, user=None):
        user_obj = None
        if user is not None:
            if user.is_authenticated():
                user_obj = user
        return self.model.objects.create(user=user_obj)


class TakenSubject(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name='taken_subjects')
    c_a = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    exam = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    total = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    grade = models.CharField(choices=GRADE, max_length=2, blank=True)
    comment = models.CharField(choices=COMMENT, max_length=200, blank=True)
    position = models.IntegerField(null=True, blank=True, default=0)

    def get_absolute_url(self):
        return reverse('subject_detail', kwargs={'slug': self.subject.slug})

    def __str__(self):
        return "{0} ({1})".format(self.subject.title, self.subject.code)


    def get_total(self, c_a, exam):
        return float(c_a) + float(exam)


    def get_grade(self, total):
        if total >= 90:
            grade = A1
        elif total >= 80:
            grade = B2
        elif total >= 75:
            grade = B3
        elif total >= 70:
            grade = C4
        elif total >= 65:
            grade = C5
        elif total >= 60:
            grade = C6
        elif total >= 50:
            grade = P
        elif total < 50:
            grade = F9
        else:
            grade = NG
        return grade


    def get_comment(self, grade):
        if grade == A1 or grade == NG:
            comment = Distinction
        elif grade == B2 or grade == NG:
            comment = Excellent
        elif grade == B3 or grade == NG:
            comment = Very_Good
        elif grade == C4 or grade == NG:
            comment = Credit
        elif grade == C5 or grade == NG:
            comment = Credit
        elif grade == C6 or grade == NG:
            comment = Credit
        elif grade == P or grade == NG:
            comment = Pass
        else:
            comment = Fail
        return comment

class Result(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    term = models.CharField(max_length=100, choices=TERM)
    session = models.CharField(max_length=100, blank=True, null=True)
    level = models.CharField(max_length=25, choices=LEVEL, null=True)
