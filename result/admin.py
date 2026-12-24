from django.contrib import admin
from django.contrib.auth.models import Group

from .models import TakenSubject, Result


class ScoreAdmin(admin.ModelAdmin):
    list_display = [
        'student', 'subject', 'c_a', 'exam', 'total', 'grade', 'comment']


admin.site.register(TakenSubject, ScoreAdmin)
admin.site.register(Result)