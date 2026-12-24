from django.contrib import admin

from .models import Session, Term, NewsAndEvents


admin.site.register(Term)
admin.site.register(Session)
admin.site.register(NewsAndEvents)
