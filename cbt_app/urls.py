from django.urls import path
from cbt_app.views import *

urlpatterns = [
    path("", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("register/", register, name="register"),
    path("exams/", exam_list, name="exam_list"),
    path("exam/<int:exam_id>/instructions/", exam_instructions, name="exam_instructions"),
    path("exam/<int:exam_id>/start/", start_exam, name="start_exam"),
    path("exam/<int:exam_id>/take/", take_exam, name="take_exam"),
    path("exam/<int:exam_id>/add-question/", add_question, name="add_question"),
    path("approve-student/<int:student_id>/", approve_student, name="approve_student"),
    path("thank-you/", thank_you, name="thank_you"),
    path("allow-retest/<int:student_id>/<int:exam_id>/", allow_retest, name="allow_retest"),

    # Admin
    path("admin-dashboard/", admin_dashboard, name="admin_dashboard"),
    path("add-student/", add_student, name="add_student"),
    path("results/", view_results, name="view_results"),
    path("assign-exam/", assign_exam, name="assign_exam"),
]
