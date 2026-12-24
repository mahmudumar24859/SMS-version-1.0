from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Student, SectionHead, Accountant


admin.site.register(Student)
admin.site.register(SectionHead)
admin.site.register(Accountant)


import csv
from django.contrib import admin
from django.http import HttpResponse
from .models import User

import csv
from django.contrib import admin
from django.http import HttpResponse
from .models import User

@admin.action(description="Export selected users to CSV")
def export_users_to_csv(modeladmin, request, queryset):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="users_export.csv"'

    writer = csv.writer(response)
    # Write Header Row including Class/Department
    writer.writerow(['Surname', 'Firstname', 'Username', 'Role', 'Class Level'])

    # Write Data Rows
    for user in queryset:
        # Resolve class level/department for students (or fallback to empty string)
        class_level = ""
        if user.is_student and user.department:
            class_level = str(user.department)

        writer.writerow([
            user.last_name,
            user.first_name,
            user.username,
            user.get_user_role or '',
            class_level
        ])

    return response

class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'first_name', 'last_name', 'get_user_role', 'department')
    actions = [export_users_to_csv]

admin.site.register(User, UserAdmin)

