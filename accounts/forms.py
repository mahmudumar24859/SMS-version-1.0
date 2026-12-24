from django import forms
from django.db import transaction
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.contrib.auth.forms import PasswordResetForm
from course.models import Program
from django.forms.widgets import DateInput
from .models import Student, User, Accountant, ClassTeacher, SectionHead, Scholarship, Payment, StudentSchoolFee, StudentDiscount, ManageSchoolFeesItems


class ImportStudentsForm(forms.Form):
    source_program = forms.ModelChoiceField(
        queryset=Program.objects.all(),
        widget=forms.Select(attrs={'class': 'browser-default custom-select form-control', 'id': 'id_source_program'}),
        label="Source Class"
    )
    target_program = forms.ModelChoiceField(
        queryset=Program.objects.all(),
        widget=forms.Select(attrs={'class': 'browser-default custom-select form-control'}),
        label="Target Class"
    )
    students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.none(),
        widget=forms.CheckboxSelectMultiple(attrs={'id': 'id_students'}),
        label="Select Students"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'source_program' in self.data:
            try:
                program_id = int(self.data.get('source_program'))
                self.fields['students'].queryset = Student.objects.filter(student__department=program_id)
            except (ValueError, TypeError):
                self.fields['students'].queryset = Student.objects.none()
        else:
            self.fields['students'].queryset = Student.objects.none()
            
            
class AccountantAddForm(UserCreationForm):
    username = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Username", )

    first_name = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Surname Name", )

    last_name = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="First & Other Name", )

    phone = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Mobile No.", )

    email = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Email", )

    password1 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control', }),
        label="Password", )

    password2 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control', }),
        label="Password Confirmation", )

    class Meta(UserCreationForm.Meta):
        model = User

    @transaction.atomic()
    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_accountant = True
        user.first_name = self.cleaned_data.get('first_name')
        user.last_name = self.cleaned_data.get('last_name')
        user.phone = self.cleaned_data.get('phone')
        user.address = self.cleaned_data.get('address')
        user.email = self.cleaned_data.get('email')
        if commit:
            user.save()
        return user

class StaffAddForm(UserCreationForm):
    username = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Username", )

    first_name = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Surname Name", )

    last_name = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="First & Other Name", )

    phone = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Mobile No.", )

    email = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Email", )

    password1 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control', }),
        label="Password", )

    password2 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control', }),
        label="Password Confirmation", )

    class Meta(UserCreationForm.Meta):
        model = User

    @transaction.atomic()
    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_lecturer = True
        user.first_name = self.cleaned_data.get('first_name')
        user.last_name = self.cleaned_data.get('last_name')
        user.phone = self.cleaned_data.get('phone')
        user.address = self.cleaned_data.get('address')
        user.email = self.cleaned_data.get('email')
        if commit:
            user.save()
        return user


class ClassTeacherAddForm(UserCreationForm):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
                'id': 'username_id'
            }
        ),
        label="Username",
    )
    phone = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
            }
        ),
        label="Mobile No.",
    )

    first_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
            }
        ),
        label="Surname Name",
    )

    last_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
            }
        ),
        label="First & Other Name",
    )

    department = forms.ModelChoiceField(
        queryset=Program.objects.all(),
        widget=forms.Select(attrs={'class': 'browser-default custom-select form-control'}),
        label="Arm",
    )

    email = forms.EmailField(
        widget=forms.TextInput(
            attrs={
                'type': 'email',
                'class': 'form-control',
            }
        ),
        label="Email Address",
    )

    password1 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control', }),
        label="Password", )

    password2 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control', }),
        label="Password Confirmation", )

    class Meta(UserCreationForm.Meta):
        model = User

    @transaction.atomic()
    def save(self):
        user = super().save(commit=False)
        user.is_class_teacher = True
        user.first_name = self.cleaned_data.get('first_name')
        user.last_name = self.cleaned_data.get('last_name')
        user.phone = self.cleaned_data.get('phone')
        user.email = self.cleaned_data.get('email')
        user.department=self.cleaned_data.get('department')
        user.save()
        teacher = ClassTeacher.objects.create(
            teacher=user,
            department=self.cleaned_data.get('department'),
        )
        teacher.save()
        return user


class ClassTeacherChangeDepartmentForm(forms.Form):
    class_teacher = forms.ModelChoiceField(queryset=ClassTeacher.objects.all(), empty_label="Select a Class Teacher")
    new_department = forms.ModelChoiceField(queryset=Program.objects.all(), empty_label="Select a Department")


class ClassTeacherRemoveDepartmentForm(forms.Form):
    class_teacher = forms.ModelChoiceField(queryset=ClassTeacher.objects.all(), empty_label="Select a Class Teacher")


class SectionHeadAddForm(UserCreationForm):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
                'id': 'username_id'
            }
        ),
        label="Username",
    )

    phone = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
            }
        ),
        label="Mobile No.",
    )

    first_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
            }
        ),
        label="Surname Name",
    )

    last_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
            }
        ),
        label="First & Other Name",
    )

    departments = forms.ModelMultipleChoiceField(
        queryset=Program.objects.all(),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'browser-default checkbox'}),
        required=True,
        label="Arms",
    )

    email = forms.EmailField(
        widget=forms.TextInput(
            attrs={
                'type': 'email',
                'class': 'form-control',
            }
        ),
        label="Email Address",
    )

    password1 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control', }),
        label="Password", )

    password2 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control', }),
        label="Password Confirmation", )

    class Meta(UserCreationForm.Meta):
        model = User

    @transaction.atomic()
    def save(self):
        user = super().save(commit=False)
        user.is_section_head = True
        user.first_name = self.cleaned_data.get('first_name')
        user.last_name = self.cleaned_data.get('last_name')
        user.phone = self.cleaned_data.get('phone')
        user.email = self.cleaned_data.get('email')
        user.save()

        section_head = SectionHead.objects.create(head=user)
        section_head.assigned_departments.set(self.cleaned_data.get('departments'))
        section_head.save()
        return user


class SectionHeadUpdateForm(UserChangeForm):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control'}),
        label="Username",
    )

    email = forms.EmailField(
        widget=forms.TextInput(attrs={'type': 'email', 'class': 'form-control'}),
        label="Email Address",
    )

    first_name = forms.CharField(
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control'}),
        label="Surname Name",
    )

    last_name = forms.CharField(
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control'}),
        label="First & Other Name",
    )

    phone = forms.CharField(
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control'}),
        label="Phone No.",
    )

    departments = forms.ModelMultipleChoiceField(
        queryset=Program.objects.all(),
        widget=forms.SelectMultiple(attrs={'class': 'browser-default custom-select form-control'}),
        label="Arms",
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'phone', 'picture', 'first_name', 'last_name', 'departments']

    def clean_departments(self):
        # Ensure that at least one department is selected for the sectional head.
        departments = self.cleaned_data.get('departments')
        if not departments:
            raise forms.ValidationError("Please select at least one department for the sectional head.")
        return departments

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data.get('username')
        user.email = self.cleaned_data.get('email')
        user.first_name = self.cleaned_data.get('first_name')
        user.last_name = self.cleaned_data.get('last_name')
        user.phone = self.cleaned_data.get('phone')
        if commit:
            user.save()
            # Update the assigned departments for the sectional head.
            section_head = SectionHead.objects.get(head=user)
            section_head.assigned_departments.set(self.cleaned_data.get('departments'))
            section_head.save()
        return user


class StudentAddForm(UserCreationForm):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', 'id': 'username_id'}),
        label="Username",
    )
    phone = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control'}),
        label="Mobile No.",
    )
    first_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control'}),
        label="Surname",
    )
    last_name = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control'}),
        label="First & Other names",
    )
    department = forms.ModelChoiceField(
        queryset=Program.objects.all(),
        widget=forms.Select(attrs={'class': 'browser-default custom-select form-control'}),
        label="Arm",
    )
    email = forms.EmailField(
        widget=forms.TextInput(attrs={'type': 'email', 'class': 'form-control'}),
        label="Email Address",
    )
    password1 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control'}),
        label="Password",
    )
    password2 = forms.CharField(
        max_length=30, widget=forms.TextInput(attrs={'type': 'password', 'class': 'form-control'}),
        label="Password Confirmation",
    )

    class Meta(UserCreationForm.Meta):
        model = User

    @transaction.atomic()
    def save(self):
        user = super().save(commit=False)
        user.is_student = True
        user.first_name = self.cleaned_data.get('first_name')
        user.last_name = self.cleaned_data.get('last_name')
        user.phone = self.cleaned_data.get('phone')
        user.email = self.cleaned_data.get('email')
        user.department = self.cleaned_data.get('department')
        user.save()

        student = Student.objects.create(
            student=user,
        )
        student.save()
        return user


class ProfileUpdateForm(UserChangeForm):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
                'id': 'username_id'
            }
        ),
        label="Username",)

    email = forms.EmailField(
        widget=forms.TextInput(attrs={'type': 'email', 'class': 'form-control', }),
        label="Email Address", )

    first_name = forms.CharField(
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Surname Name", )

    last_name = forms.CharField(
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="First & Other Name", )

    phone = forms.CharField(
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Phone No.", )


    class Meta:
        model = User
        fields = ['username', 'email', 'phone', 'picture', 'first_name', 'last_name']


class StudentUpdateForm(UserChangeForm):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={
                'type': 'text',
                'class': 'form-control',
                'id': 'username_id'
            }
        ),
        label="Username",)

    email = forms.EmailField(
        widget=forms.TextInput(attrs={'type': 'email', 'class': 'form-control', }),
        label="Email Address", )

    first_name = forms.CharField(
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Surname Name", )

    last_name = forms.CharField(
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="First & Other Name", )

    phone = forms.CharField(
        widget=forms.TextInput(attrs={'type': 'text', 'class': 'form-control', }),
        label="Phone No.", )

    department = forms.ModelChoiceField(
        queryset=Program.objects.all(),
        widget=forms.Select(attrs={'class': 'browser-default custom-select form-control'}),
        label="Arm",
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'department', 'phone', 'picture', 'first_name', 'last_name']


class EmailValidationOnForgotPassword(PasswordResetForm):
    def clean_email(self):
        email = self.cleaned_data['email']
        if not User.objects.filter(email__iexact=email, is_active=True).exists():
            msg = "There is no user registered with the specified E-mail address. "
            self.add_error('email', msg)
            return email

class StudentTraitsForm(forms.Form):

    #Attendance
    days_absent = forms.CharField(max_length=25)

    # Comments
    comment = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}))


class ManageSchoolFeesItemsForm(forms.ModelForm):
    class Meta:
        model = ManageSchoolFeesItems
        fields = ['name', 'amount', 'billing_type', 'term', 'session', 'program', 'is_mandatory']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter fee item name'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter amount'}),
            'billing_type': forms.Select(attrs={'class': 'form-control'}),
            'term': forms.Select(attrs={'class': 'form-control'}),
            'session': forms.Select(attrs={'class': 'form-control'}),
            'program': forms.Select(attrs={'class': 'form-control'}),
            'is_mandatory': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class StudentDiscountForm(forms.ModelForm):
    class Meta:
        model = StudentDiscount
        fields = ('fee_item', 'discount_type', 'amount', 'term')

    def __init__(self, *args, **kwargs):
        fee_items = kwargs.pop('fee_items', None)
        super().__init__(*args, **kwargs)
        self.fields['fee_item'].widget.attrs.update({'class': 'form-control'})
        self.fields['discount_type'].widget.attrs.update({'class': 'form-control'})
        self.fields['term'].widget.attrs.update({'class': 'form-control'})
        self.fields['amount'].widget.attrs.update({'class': 'form-control'})
        if fee_items is not None:
            self.fields['fee_item'].queryset = fee_items

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        discount_type = self.cleaned_data.get('discount_type')

        if discount_type == 'percentage' and amount > 100:
            raise forms.ValidationError("Percentage discount cannot exceed 100%.")

        return amount


class StudentSchoolFeeForm(forms.ModelForm):
    class Meta:
        model = StudentSchoolFee
        fields = ['fee_item', 'original_amount', 'status', 'term']

    def __init__(self, *args, **kwargs):
        fee_items = kwargs.pop('fee_items', None)
        super().__init__(*args, **kwargs)
        if fee_items:
            self.fields['fee_item'].queryset = fee_items

    def clean_original_amount(self):
        original_amount = self.cleaned_data.get('original_amount')
        if original_amount is None or original_amount <= 0:
            raise forms.ValidationError("Amount must be a positive number.")
        return original_amount

class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['amount_paid', 'payment_method', 'bank', 'teller_no', 'term']

    payment_date = forms.DateTimeField(widget=forms.TextInput(
            attrs={
                'type': 'date',
                'class': 'form-control',
            }
        ),
        required=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount_paid'].label = "Amount Paid"
        self.fields['payment_method'].label = "Payment Method"
        self.fields['bank'].label = "Bank"
        self.fields['teller_no'].label = "Teller Number"
        self.fields['payment_date'].label = "Payment Date"
        self.fields['term'].label = "Term"



class ScholarshipForm(forms.ModelForm):
    class Meta:
        model = Scholarship
        fields = ['scholarship_type', 'amount', 'apply_to_all_fees', 'term']