from django.db import models
from django.contrib.auth.models import User


class Subject(models.Model):
    name = models.CharField(max_length=200)

    def __str__(self):
        return self.name


class Exam(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="exams")
    name = models.CharField(max_length=200)   
    duration_minutes = models.PositiveIntegerField(default=30)
    published = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.subject})"


class Question(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    marks = models.IntegerField(default=1)
    correct_option = models.ForeignKey('Choices', on_delete=models.SET_NULL, null=True, related_name='+')

    def __str__(self):
        return self.text[:50]


class Choices(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.text} ({'Correct' if self.is_correct else 'Wrong'})"


class ExamAttempt(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="exam_attempts")
    started = models.DateTimeField(auto_now_add=True)
    completed = models.DateTimeField(null=True, blank=True)
    total = models.IntegerField(default=0)  
    score = models.IntegerField(default=0)  

    def __str__(self):
        return f"{self.student.username} - {self.exam.name} (Score: {self.score})"


class Answer(models.Model):
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(Choices, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.attempt.student.username} - {self.question.text[:30]} → {self.selected_option}"


class AssessmentAssignment(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="assignments")
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="assigned_exams")
    assigned_on = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=True)  # Active assignment flag

    def __str__(self):
        return f"{self.student.username} assigned to {self.exam.name}"
