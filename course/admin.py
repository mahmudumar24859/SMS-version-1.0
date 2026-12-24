from django.contrib import admin
from django.contrib.auth.models import Group

from .models import Program, Subject, SubjectAllocation, Upload


admin.site.register(Program)
admin.site.register(Subject)
admin.site.register(SubjectAllocation)
admin.site.register(Upload)
