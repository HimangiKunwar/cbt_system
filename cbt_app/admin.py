from django.contrib import admin
from .models import Subject, Exam, Question, Choices

class ChoicesInline(admin.TabularInline):
    model = Choices
    extra = 1

class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("name", "subject", "duration_minutes", "published")
    inlines = [QuestionInline]

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "exam", "marks")
    inlines = [ChoicesInline]

admin.site.register(Subject)
admin.site.register(Choices)
