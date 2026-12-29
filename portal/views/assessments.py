from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ..forms import AssessmentScheduleForm, ScoreForm
from ..models import Courses, CustomUser, Students, Subjects, TestDetails, TestScores
from ..permissions import FACULTY, STUDENT, roles_required
from ..services.imports import import_marks


@roles_required(FACULTY)
def get_test_details(request):
    return staff_view_test_details(request)


@roles_required(FACULTY)
def staff_view_test_details(request):
    values = request.POST if request.method == "POST" else request.GET
    rows = TestDetails.objects.filter(
        subject_code__staff_id=request.user
    ).select_related("subject_code")
    if values.get("department"):
        rows = rows.filter(subject_code__course_id__course_name=values["department"])
    if values.get("semester"):
        rows = rows.filter(semester=values["semester"])
    return render(
        request,
        "portal/assessments/schedule_list.html",
        {
            "tests": rows,
            "departments": Courses.objects.filter(
                subjects__staff_id=request.user
            ).distinct(),
            "filters": values,
            "show_semester": True,
        },
    )


@roles_required(FACULTY)
@require_POST
def excel_dump_view(request):
    try:
        count = import_marks(request.FILES.get("file"), faculty=request.user)
        messages.success(request, f"Imported {count} result records.")
    except ValidationError as error:
        messages.error(request, "; ".join(error.messages))
    return redirect("portal:assessment_create")


@roles_required(FACULTY)
def add_results(request):
    subjects = Subjects.objects.filter(staff_id=request.user)
    return render(request, "portal/assessments/entry.html", {"subjects": subjects})


@roles_required(FACULTY)
@require_POST
def add_testdetails_form_save(request):
    get_object_or_404(
        Subjects, subject_code=request.POST.get("subject_code"), staff_id=request.user
    )
    form = AssessmentScheduleForm(request.POST)
    form.fields["subject_code"].queryset = Subjects.objects.filter(
        staff_id=request.user
    )
    if form.is_valid():
        form.save()
        messages.success(request, "Assessment schedule saved.")
    else:
        messages.error(request, form.errors.as_text())
    return redirect("portal:assessment_create")


@roles_required(FACULTY)
def filter_for_edit_results(request):
    return staff_manage_testscore(request)


@roles_required(FACULTY)
def staff_manage_testscore(request):
    values = request.POST if request.method == "POST" else request.GET
    rows = TestScores.objects.filter(
        subject_code__staff_id=request.user
    ).select_related("subject_code", "usn")
    if values.get("department"):
        rows = rows.filter(subject_code__course_id__course_name=values["department"])
    if values.get("subject_code"):
        rows = rows.filter(subject_code=values["subject_code"])
    return render(
        request,
        "portal/assessments/result_list.html",
        {
            "tests": rows,
            "departments": Courses.objects.filter(
                subjects__staff_id=request.user
            ).distinct(),
            "subcodes": Subjects.objects.filter(staff_id=request.user),
            "filters": values,
        },
    )


@roles_required(FACULTY)
def edit_testdetails_form(request):
    return redirect("portal:assessment_schedule")


@roles_required(FACULTY)
def edit_testdetails(request, testdetails_id):
    record = get_object_or_404(
        TestDetails, pk=testdetails_id, subject_code__staff_id=request.user
    )
    if request.method == "POST":
        get_object_or_404(
            Subjects,
            subject_code=request.POST.get("subject_code"),
            staff_id=request.user,
        )
        form = AssessmentScheduleForm(request.POST, instance=record)
        form.fields["subject_code"].queryset = Subjects.objects.filter(
            staff_id=request.user
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Assessment schedule updated.")
            return redirect("portal:assessment_schedule")
        messages.error(request, form.errors.as_text())
    return render(
        request, "portal/assessments/schedule_form.html", {"testdetails": record}
    )


@roles_required(FACULTY)
def edit_testscores_form(request):
    return redirect("portal:results")


@roles_required(FACULTY)
def edit_testscores(request, testscores_id):
    testscores = get_object_or_404(
        TestScores, id=testscores_id, subject_code__staff_id=request.user
    )
    if request.method == "POST":
        form = ScoreForm(request.POST)
        if form.is_valid():
            for name in ("test1", "test2", "test3", "attendance"):
                setattr(testscores, name, form.cleaned_data[name])
            testscores.save()
            messages.success(request, "Scores updated successfully.")
        else:
            messages.error(request, form.errors.as_text())
        return redirect("portal:result_update", testscores_id=testscores_id)
    return render(
        request,
        "portal/assessments/result_form.html",
        {
            "testscores": testscores,
            "cie_score_max": getattr(settings, "CIE_SCORE_MAX", 50),
        },
    )


@roles_required(STUDENT)
def student_view_results(request):
    student = CustomUser.objects.get(id=request.user.id)
    test_scores = TestScores.objects.filter(usn_id=student)

    return render(
        request,
        "portal/assessments/my_results.html",
        {"student": student, "test_scores": test_scores},
    )


@roles_required(STUDENT)
def cie_schedule(request):
    student = get_object_or_404(Students, admin=request.user)
    subjects = Subjects.objects.filter(course_id=student.course_id)
    return render(
        request,
        "portal/assessments/my_schedule.html",
        {
            "subjects": subjects,
            "tests": TestDetails.objects.filter(
                subject_code__in=subjects
            ).select_related("subject_code"),
        },
    )
