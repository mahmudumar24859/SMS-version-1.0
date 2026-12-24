from django.db import models
from django.urls import reverse
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models.signals import post_save
from django.dispatch import receiver
from app.models import Term, Session
from django.db.models import Q
from PIL import Image

from course.models import Program


class UserManager(UserManager):
    def search(self, query=None):
        qs = self.get_queryset()
        if query is not None:
            or_lookup = (Q(username__icontains=query) |
                         Q(first_name__icontains=query)|
                         Q(last_name__icontains=query)|
                         Q(email__icontains=query)
                        )
            qs = qs.filter(or_lookup).distinct() # distinct() is often necessary with Q lookups
        return qs


class User(AbstractUser):
    username = models.CharField(max_length=255, unique=True)
    is_student = models.BooleanField(default=False)
    is_lecturer = models.BooleanField(default=False)
    is_section_head = models.BooleanField(default=False)
    is_class_teacher = models.BooleanField(default=False)
    is_accountant = models.BooleanField(default=False)
    department = models.ForeignKey(
        Program, on_delete=models.SET_NULL, null=True, blank=True)
    phone = models.CharField(max_length=60, blank=True, null=True)
    address = models.CharField(max_length=60, blank=True, null=True)
    picture = models.ImageField(upload_to='profile_pictures/%y/%m/%d/', default='default.png', null=True)
    email = models.EmailField(blank=True, null=True)

    objects = UserManager()

    @property
    def get_full_name(self):
        full_name = self.username
        if self.first_name and self.last_name:
            full_name = self.first_name + " " + self.last_name
        return full_name

    def __str__(self):
        return '{} ({})'.format(self.username, self.get_full_name)

    def get_class_teacher_department(self):
        if self.is_class_teacher:
            teacher = ClassTeacher.objects.get(teacher=self)
            return teacher.department
        return None

    @property
    def get_user_role(self):
        if self.is_superuser:
            return "Admin"
        elif self.is_student:
            return "Student"
        elif self.is_lecturer:
            return "Teacher"
        elif self.is_section_head:
            return "Sectional Head"
        elif self.is_class_teacher:
            return "Class Teacher"
        elif self.is_accountant:
            return "School Accountant"

    def get_picture(self):
        try:
            return self.picture.url
        except:
            no_picture = settings.MEDIA_URL + 'default.png'
            return no_picture

    def get_absolute_url(self):
        return reverse('profile_single', kwargs={'id': self.id})

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        try:
            img = Image.open(self.picture.path)
            if img.height > 300 or img.width > 300:
                output_size = (300, 300)
                img.thumbnail(output_size)
                img.save(self.picture.path)
        except:
            pass

    def delete(self, *args, **kwargs):
        if self.picture.url != settings.MEDIA_URL + 'default.png':
            self.picture.delete()
        super().delete(*args, **kwargs)


class SectionHead(models.Model):
    head = models.OneToOneField(User, on_delete=models.CASCADE)
    assigned_departments = models.ManyToManyField(Program)

    def __str__(self):
        return self.head.get_full_name()


class ClassTeacher(models.Model):
    teacher = models.OneToOneField(User, on_delete=models.CASCADE)
    department = models.ForeignKey(Program, on_delete=models.CASCADE, null=True)

    def __str__(self):
        return self.teacher.get_full_name

class Accountant(models.Model):
    accountant = models.OneToOneField(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.accountant.get_full_name

class StudentManager(models.Manager):
    def search(self, query=None):
        qs = self.get_queryset()
        if query is not None:
            or_lookup = (Q(level__icontains=query))
            qs = qs.filter(or_lookup).distinct() # distinct() is often necessary with Q lookups
        return qs


class Student(models.Model):
    student = models.OneToOneField(User, on_delete=models.CASCADE)
    class_teacher = models.ForeignKey(ClassTeacher, on_delete=models.SET_NULL, null=True)
    comments = models.TextField(default="No comments", blank=True, null=True)
        
    #Attendance
    days_absent = models.CharField(default=0, max_length=25)



    objects = StudentManager()

    def __str__(self):
        return self.student.get_full_name

    def _get_student_class_teacher_name(self):
        if self.class_teacher:
            return self.class_teacher.teacher.get_full_name()
        else:
            # If the student doesn't have a class teacher, try to find a class teacher
            # based on the student's department
            class_teacher = ClassTeacher.objects.filter(department=self.student.department).first()
            if class_teacher:
                return class_teacher.teacher.get_full_name()
            else:
                return "N/A"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('profile_single', kwargs={'id': self.id})

    def delete(self, *args, **kwargs):
        self.student.delete()
        super().delete(*args, **kwargs)




class ManageSchoolFeesItems(models.Model):
    BILLING_TYPE_CHOICES = [
        ('termly', 'Termly'),
        ('sessional', 'Sessional'),
        ('once', 'Once'),
    ]

    name = models.CharField(max_length=255)  # Name of the fee item
    amount = models.DecimalField(max_digits=10, decimal_places=2)  # The amount for this fee item
    billing_type = models.CharField(max_length=10, choices=BILLING_TYPE_CHOICES, default='termly')  # Billing type (termly, sessional, once)
    term = models.ForeignKey(Term, on_delete=models.CASCADE, blank=True, null=True)  # ForeignKey to Term model
    session = models.ForeignKey(Session, on_delete=models.CASCADE, blank=True, null=True)  # ForeignKey to Session model
    program = models.ForeignKey(Program, on_delete=models.CASCADE, blank=True, null=True)  # ForeignKey to Program model
    is_mandatory = models.BooleanField(default=True)  # Indicates if the fee item is mandatory
    created_at = models.DateTimeField(auto_now_add=True)  # Timestamp when the record is created
    updated_at = models.DateTimeField(auto_now=True)  # Timestamp when the record is updated

    def __str__(self):
        return f"{self.name} - {self.program} - {self.amount}"


class StudentDiscount(models.Model):
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    fee_item = models.ForeignKey(ManageSchoolFeesItems, on_delete=models.CASCADE)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPE_CHOICES)
    term = models.ForeignKey(Term, on_delete=models.CASCADE, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        # Ensure that amount is not None before comparison
        if self.discount_type == 'percentage' and self.amount is not None:
            if self.amount > 100:
                raise ValidationError("Percentage discount cannot exceed 100%.")

    def save(self, *args, **kwargs):
        self.clean()  # Ensure the clean method is called
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} - {self.fee_item} - {self.amount}"


class StudentSchoolFee(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    fee_item = models.ForeignKey(ManageSchoolFeesItems, on_delete=models.CASCADE)
    original_amount = models.DecimalField(max_digits=10, decimal_places=2)  # The original fee amount
    discounted_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)  # Fee after discount
    status = models.CharField(max_length=50, choices=[('completed', 'Completed'), ('uncompleted', 'Uncompleted'), ('unpaid', 'Unpaid')], default='unpaid')
    term = models.ForeignKey(Term, on_delete=models.CASCADE, blank=True, null=True)  # Link fee to a specific term

    class Meta:
        unique_together = ('student', 'fee_item', 'term')  # Prevent duplicates within the same term


    def calculate_discount(self):
        """Apply the discount and update the discounted amount."""
        total_discount = 0
        student_discounts = StudentDiscount.objects.filter(student=self.student, fee_item=self.fee_item)

        # Apply all discounts
        for discount in student_discounts:
            if discount.discount_type == 'percentage':
                total_discount += (self.original_amount * (discount.amount / 100))
            elif discount.discount_type == 'fixed':
                total_discount += discount.amount

        # Update discounted amount
        self.discounted_amount = self.original_amount - total_discount
        self.save()

    def save(self, *args, **kwargs):
        if StudentSchoolFee.objects.filter(student=self.student, fee_item=self.fee_item).exclude(id=self.id).exists():
            raise ValidationError("An entry for this student and fee item already exists.")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} - {self.fee_item} - {self.status}"



@receiver(post_save, sender=StudentSchoolFee)
def apply_discount(sender, instance, created, **kwargs):
    if created:
        instance.calculate_discount()  # Apply discount right after creation


class Payment(models.Model):
    student_fee = models.ForeignKey(StudentSchoolFee, on_delete=models.CASCADE, related_name='payments')
    payment_method = models.CharField(max_length=20, choices=[('cash', 'Cash'), ('bank', 'Bank')])
    bank = models.CharField(max_length=50, choices=[('jaiz', 'Jaiz Bank'), ('access', 'Access Bank')], blank=True, null=True)
    teller_no = models.CharField(max_length=20, blank=True, null=True)
    payment_date = models.DateField(auto_now_add=True)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    term = models.ForeignKey(Term, on_delete=models.CASCADE, blank=True, null=True)  # Link payment to the specific term

    def __str__(self):
        return f"Payment of {self.amount_paid} for {self.student_fee} in {self.term}"


class Scholarship(models.Model):
    SCHOLARSHIP_TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    scholarship_type = models.CharField(max_length=20, choices=SCHOLARSHIP_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)  # Percentage or fixed amount
    apply_to_all_fees = models.BooleanField(default=True)  # If true, applies to all fees
    term = models.ForeignKey(Term, on_delete=models.CASCADE, blank=True, null=True)  # Link scholarship to a specific term

    def __str__(self):
        return f"{self.student} - {self.get_scholarship_type_display()} - {self.amount} for {self.term}"


class RemovedFeeItem(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    fee_item = models.ForeignKey(ManageSchoolFeesItems, on_delete=models.CASCADE)
    term = models.ForeignKey(Term, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('student', 'fee_item', 'term')

