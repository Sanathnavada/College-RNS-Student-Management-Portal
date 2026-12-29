from ..services.imports import import_marks
from django.conf import settings

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.exceptions import ValidationError

from django.db import transaction

from django.http import HttpResponse, HttpResponseRedirect

from django.shortcuts import get_object_or_404, redirect, render

from django.views.decorators.http import require_POST

from ..permissions import roles_required, ADMINISTRATOR, FACULTY, STUDENT

from ..models import CustomUser, Courses, Staff, Students, Subjects, TestDetails, TestScores

from ..forms import ScoreForm





@roles_required(FACULTY)
@login_required
def get_test_details(request):
    departments = Courses.objects.filter(subjects__staff_id=request.user).distinct()
    return render(request,"staff_template/get_test_details_template.html",{"departments":departments})

@roles_required(FACULTY)
@login_required
def staff_view_test_details(request):
    department = request.POST.get('department')
    semester = request.POST.get('semester')
    tests = TestDetails.objects.filter(subject_code__staff_id=request.user, subject_code__course_id__course_name=department, semester=semester)
    return render(request, "staff_template/view_test_details.html", {"tests": tests})

@roles_required(FACULTY)
@require_POST
def excel_dump_view(request):
    try:
        count = import_marks(request.FILES.get('file'), faculty=request.user)
        messages.success(request, f'Imported {count} result records.')
    except ValidationError as error:
        messages.error(request, '; '.join(error.messages))
    return redirect('add_results')

@roles_required(FACULTY)
@login_required
def add_results(request):
    subjects = Subjects.objects.filter(staff_id=request.user)
    return render(request,"staff_template/add_results_template.html",{"subjects":subjects})

@roles_required(FACULTY)
@login_required
def add_testdetails_form_save(request):
    if request.method != "POST":
        return HttpResponse("METHOD NOT ALLOWED")
    else:
        subject_code = request.POST.get("subject_code")
        semester = request.POST.get("semester")
        test1_date = request.POST.get("test1_date")
        test2_date = request.POST.get("test2_date")
        test3_date = request.POST.get("test3_date")
        
        get_object_or_404(Subjects, subject_code=subject_code, staff_id=request.user)
        try:
            with transaction.atomic():
                subject = get_object_or_404(Subjects, subject_code=subject_code, staff_id=request.user)  # Fetch the Subjects instance
                testdetails = TestDetails.objects.create(
                    subject_code=subject,  # Assign the Subjects instance
                    semester=semester,
                    test1_date=test1_date,
                    test2_date=test2_date,
                    test3_date=test3_date,
                )
                messages.success(request, "ADDED TEST DETAILS!")
                return HttpResponseRedirect("/add_results")
        except Exception as e:
            with transaction.atomic():
                transaction.set_rollback(True)
                messages.error(request, "FAILED TO ADD TEST DETAILS - " + str(e))
            return HttpResponseRedirect("/add_results")

@roles_required(FACULTY)
@login_required
def filter_for_edit_results(request):
    departments = Courses.objects.filter(subjects__staff_id=request.user).distinct()
    subcodes = Subjects.objects.filter(staff_id=request.user)
    return render(request,"staff_template/filter_for_edit_results.html",{"departments":departments,"subcodes":subcodes})

@roles_required(FACULTY)
@login_required
def staff_manage_testscore(request):
    department = request.POST.get('department')
    subjectcode = request.POST.get('subject_code')
    tests = TestScores.objects.filter(subject_code__staff_id=request.user, subject_code__course_id__course_name=department,subject_code=subjectcode)
    return render(request,"staff_template/staff_manage_testscore.html",{"tests":tests})

@roles_required(FACULTY)
@login_required
def edit_testdetails_form(request):
    test = TestDetails.objects.filter(subject_code__staff_id=request.user)
    return render(request,"staff_template/edit_testdetails.html" ,{"test":test})

@roles_required(FACULTY)
@login_required
def edit_testdetails(request, testdetails_id):
    testdetails = get_object_or_404(TestDetails, id=testdetails_id, subject_code__staff_id=request.user)

    if request.method == 'POST':
        subject_code = request.POST.get("subject_code")
        semester = request.POST.get("semester")
        test1_date = request.POST.get("test1_date")
        test2_date = request.POST.get("test2_date")
        test3_date = request.POST.get("test3_date")

        get_object_or_404(Subjects, subject_code=subject_code, staff_id=request.user)
        try:
            subject = get_object_or_404(Subjects, subject_code=subject_code, staff_id=request.user)
            testdetails.subject_code = subject
            testdetails.semester = semester
            testdetails.test1_date = test1_date
            testdetails.test2_date = test2_date
            testdetails.test3_date = test3_date
            testdetails.save()

            messages.success(request, "SUCCESSFULLY UPDATED THE DETAILS")
            return HttpResponseRedirect("/edit_testdetails/" + str(testdetails_id))

        except Exception as e:
            messages.error(request, "FAILED TO UPDATE THE DETAILS - " + str(e))
            return HttpResponseRedirect("/edit_testdetails/" + str(testdetails_id))

    else:
        return render(request, "staff_template/edit_testdetails.html", {"testdetails": testdetails})

@roles_required(FACULTY)
@login_required
def edit_testscores_form(request):
    test = TestScores.objects.filter(subject_code__staff_id=request.user)
    return render(request,"staff_template/edit_testscores.html" ,{"test":test})

@roles_required(FACULTY)
@login_required
def edit_testscores(request, testscores_id):
    testscores = get_object_or_404(TestScores, id=testscores_id, subject_code__staff_id=request.user)
    
    if request.method == 'POST':
        test1_scores = request.POST.get("test1")
        test2_scores = request.POST.get("test2")
        test3_scores = request.POST.get("test3")
        attendance = request.POST.get("attendance")

        try:
            form = ScoreForm(request.POST)
            if not form.is_valid():
                raise ValidationError(form.errors.as_text())
            for name in ('test1', 'test2', 'test3', 'attendance'):
                setattr(testscores, name, form.cleaned_data[name])
            testscores.save()

            messages.success(request, "SUCCESSFULLY UPDATED SCORES")
            return HttpResponseRedirect("/edit_testscores/" + str(testscores_id))

        except Exception as e:
            messages.error(request, "FAILED TO UPDATE THE SCORES - " + str(e))
            return HttpResponseRedirect("/edit_testscores/" + str(testscores_id))

    else:
        return render(request, "staff_template/edit_testscores.html", {"testscores": testscores, 'cie_score_max': getattr(settings, 'CIE_SCORE_MAX', 50)})

@roles_required(STUDENT)
@login_required
def student_view_results(request):
    student = CustomUser.objects.get(id=request.user.id)
    test_scores = TestScores.objects.filter(usn_id=student)
    
    return render(request, "student_template/student_view_results.html", {"student": student, "test_scores": test_scores})

@roles_required(STUDENT)
@login_required
def cie_schedule(request):
    subjects = Subjects.objects.all()
    tests = TestDetails.objects.all()
    return render(request,"student_template/view_test_details.html",{"tests":tests, "subjects":subjects})
