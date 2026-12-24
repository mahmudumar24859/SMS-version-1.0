from django import forms
from django.contrib.auth.models import User

from accounts.models import User
from .models import Program, Subject, SubjectAllocation, Upload, UploadVideo

# User = settings.AUTH_USER_MODEL

class ProgramForm(forms.ModelForm):
    class Meta:
        model = Program
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update({'class': 'form-control'})
        self.fields['summary'].widget.attrs.update({'class': 'form-control'})


class SubjectAddForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update({'class': 'form-control'})
        self.fields['code'].widget.attrs.update({'class': 'form-control'})
        self.fields['program'].widget.attrs.update({'class': 'form-control'})
        self.fields['term'].widget.attrs.update({'class': 'form-control'})


class SubjectAllocationForm(forms.ModelForm):
    subjects = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.all(),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'browser-default checkbox'}),
        required=True
    )
    teacher = forms.ModelChoiceField(
        queryset=User.objects.filter(is_lecturer=True),
        widget=forms.Select(attrs={'class': 'browser-default custom-select'}),
        label="Teacher",
    )

    class Meta:
        model = SubjectAllocation
        fields = ['teacher', 'subjects']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user')
        current_term = kwargs.pop('current_term', None)
        super(SubjectAllocationForm, self).__init__(*args, **kwargs)

        # Filter teachers based on is_lecturer
        self.fields['teacher'].queryset = User.objects.filter(is_lecturer=True)

        # Filter subjects based on the current term
        if current_term:
            self.fields['subjects'].queryset = Subject.objects.filter(term=current_term)


class EditSubjectAllocationForm(forms.ModelForm):
    subjects = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.none(),  # We'll set this dynamically in __init__
        widget=forms.CheckboxSelectMultiple,
        required=True
    )
    teacher = forms.ModelChoiceField(
        queryset=User.objects.filter(is_lecturer=True),
        widget=forms.Select(attrs={'class': 'browser-default custom-select'}),
        label="Teacher",
    )

    class Meta:
        model = SubjectAllocation
        fields = ['teacher', 'subjects']

    def __init__(self, *args, **kwargs):
        super(EditSubjectAllocationForm, self).__init__(*args, **kwargs)
        self.fields['teacher'].queryset = User.objects.filter(is_lecturer=True)

        if self.instance:
            current_term = self.instance.subjects.first().term
            self.fields['subjects'].queryset = Subject.objects.filter(term=current_term)


# Upload files to specific subject
class UploadFormFile(forms.ModelForm):
    class Meta:
        model = Upload
        fields = ('title', 'file', 'subject',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update({'class': 'form-control'})
        self.fields['file'].widget.attrs.update({'class': 'form-control'})


# Upload video to specific subject
class UploadFormVideo(forms.ModelForm):
    class Meta:
        model = UploadVideo
        fields = ('title', 'video', 'subject',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update({'class': 'form-control'})
        self.fields['video'].widget.attrs.update({'class': 'form-control'})
