from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils import timezone
import random
from django.http import HttpResponseForbidden, HttpResponseNotFound
from .models import *
from .forms import * 
from django.core.mail import send_mail
from django.conf import settings

def is_admin(user):
    return user.is_staff or user.is_superuser

def thank_you(request):
    return render(request, "thank_you.html")

@login_required
@user_passes_test(is_admin)
def allow_retest(request, student_id, exam_id):
    """Allow admin to reset a student's exam attempt"""
    attempts = ExamAttempt.objects.filter(student_id=student_id, exam_id=exam_id)
    if attempts.exists():
        attempts.delete()  # ❌ Purane attempts delete ho jayenge
        messages.success(request, "Re-test access granted successfully!")
    else:
        messages.info(request, "Student has not attempted this exam yet.")
    return redirect("admin_dashboard")

@login_required
@user_passes_test(is_admin)
def approve_student(request, student_id):
    student = get_object_or_404(User, id=student_id, is_staff=False)

    # ✅ Approve student
    student.is_active = True
    student.save()

    # ✅ Send email with credentials
    send_mail(
        subject="Your Exam Portal Access Approved 🎉",
        message=f"Hello {student.username},\n\nYour account has been approved.\n\nLogin with:\nUsername: {student.username}\nEmail: {student.email}\n\nNow you can access the exams portal.\n\nBest wishes,\nAdmin",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[student.email],
        fail_silently=True,
    )

    messages.success(request, f"{student.username} approved successfully!")
    return redirect("admin_dashboard")

@login_required
def exam_instructions(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id, published=True)
    if request.user.is_staff:
        return redirect("exam_list")
    if request.method == "POST":
        return redirect("start_exam", exam_id=exam.id)
    return render(request, "exam_instructions.html", {"exam": exam})

def is_admin(user):
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    exams = Exam.objects.all()
    attempts = ExamAttempt.objects.select_related("student", "exam").all()

    from django.contrib.auth.models import User
    students = User.objects.filter(is_staff=False, is_superuser=False)

    return render(request, "admin_dashboard.html", {
        "exams": exams,
        "attempts": attempts,
        "students": students,
        "students_count": students.count(),
    })


@login_required
@user_passes_test(is_admin)
def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Student account created successfully!")
            return redirect("admin_dashboard")
    else:
        form = RegisterForm()
    return render(request, "register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            if user.is_staff:
                return redirect("admin_dashboard")
            return redirect("exam_list")
        else:
            messages.error(request, "Invalid credentials")
    return render(request, "login.html")


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def exam_list(request):
    # Show only published exams assigned to this user (unless staff)
    if request.user.is_staff:
        exams = Exam.objects.filter(published=True).select_related("subject")
    else:
        exams = Exam.objects.filter(
            published=True,
            assignments__student=request.user,
            assignments__active=True
        ).select_related("subject").distinct()

    attempts = ExamAttempt.objects.filter(student_id=request.user.id)
    attempted_exam_ids = attempts.values_list("exam_id", flat=True)
    return render(request, "exam_list.html", {
        "exams": exams,
        "attempted_exam_ids": attempted_exam_ids
    })


@login_required
def start_exam(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id, published=True)

    # Check assignment before allowing start (except staff)
    if not request.user.is_staff:
        assigned = AssessmentAssignment.objects.filter(
            exam=exam, student=request.user, active=True
        ).exists()
        if not assigned:
            return render(request, 'access_denied.html', {'message': 'You are not assigned this exam.'})

    attempt = ExamAttempt.objects.create(
        student=request.user,
        exam=exam,
        total=exam.questions.count()
    )
    for q in exam.questions.all():
        Answer.objects.create(attempt=attempt, question=q)
    return redirect("take_exam", exam_id=exam.id)


@login_required
def take_exam(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id, published=True)

    # Check assignment before taking exam (except staff)
    if not request.user.is_staff:
        assigned = AssessmentAssignment.objects.filter(
            exam=exam, student=request.user, active=True
        ).exists()
        if not assigned:
            return render(request, 'access_denied.html', {'message': 'You are not assigned this exam.'})

    attempt, created = ExamAttempt.objects.get_or_create(
        exam=exam,
        student=request.user,
        defaults={"total": exam.questions.count()}
    )

    # Shuffle questions for each attempt
    questions = list(exam.questions.all())
    random.shuffle(questions)

    if created:
        for q in questions:
            Answer.objects.create(attempt=attempt, question=q)

    if request.method == "POST":
        score = 0
        for q in questions:
            selected = request.POST.get(str(q.id))
            ans_obj = Answer.objects.get(attempt=attempt, question=q)
            if selected:
                try:
                    choice_obj = Choices.objects.get(pk=selected)
                    ans_obj.selected_option = choice_obj
                    ans_obj.save()

                    if q.correct_option and choice_obj.id == q.correct_option.id:
                        score += 1
                except Choices.DoesNotExist:
                    pass
            else:
                ans_obj.selected_option = None
                ans_obj.save()

        attempt.score = score
        attempt.completed = timezone.now()
        attempt.save()

        if not request.user.is_staff:
            return render(request, "thank_you.html", {"exam": exam})
        return redirect("result", exam_id=exam.id, attempt_id=attempt.id)

    duration_seconds = exam.duration_minutes * 60
    return render(request, "take_exam.html", {
        "exam": exam,
        "attempt": attempt,
        "questions": questions,
        "duration_seconds": duration_seconds
    })


@login_required
@user_passes_test(is_admin)
def view_results(request):
    attempts = ExamAttempt.objects.select_related("exam", "student").all().order_by("-completed")
    return render(request, "result_admin.html", {"attempts": attempts})


@login_required
@user_passes_test(is_admin)
def add_student(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            student = form.save(commit=False)
            student.is_staff = False
            student.is_superuser = False
            student.save()
            messages.success(request, f"Student '{student.username}' added successfully!")
            return redirect("admin_dashboard")
    else:
        form = RegisterForm()

    return render(request, "add_students.html", {"form": form})


@login_required
@user_passes_test(is_admin)
def add_question(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)

    if request.method == "POST":
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = form.save(commit=False)
            question.exam = exam
            question.save()

            Choices.objects.create(question=question, text=form.cleaned_data["option1"])
            Choices.objects.create(question=question, text=form.cleaned_data["option2"])
            Choices.objects.create(question=question, text=form.cleaned_data["option3"])
            Choices.objects.create(question=question, text=form.cleaned_data["option4"])

            correct_option_number = form.cleaned_data["correct_option"]
            correct_choice = question.choices.all()[int(correct_option_number) - 1]
            question.correct_option = correct_choice
            question.save()

            messages.success(request, "Question added successfully!")
            return redirect("admin_dashboard")
    else:
        form = QuestionForm()

    return render(request, "add_question.html", {"form": form, "exam": exam})

# Add this view for assigning exams to students by admin
@login_required
@user_passes_test(is_admin)
def assign_exam(request):
    from django.contrib.auth.models import User

    exams = Exam.objects.filter(published=True)
    students = User.objects.filter(is_staff=False, is_superuser=False)

    if request.method == "POST":
        exam_id = request.POST.get("exam")
        user_id = request.POST.get("student")

        exam = get_object_or_404(Exam, id=exam_id)
        student = get_object_or_404(User, id=user_id)

        # Create or activate assignment
        assignment, created = AssessmentAssignment.objects.get_or_create(
            exam=exam,
            student=student,
            defaults={'active': True}
        )
        if not created and not assignment.active:
            assignment.active = True
            assignment.save()

        messages.success(request, f"Exam '{exam.name}' assigned to {student.username} successfully!")
        return redirect("admin_dashboard")

    return render(request, "assign_exam.html", {
        "exams": exams,
        "students": students,
    })
