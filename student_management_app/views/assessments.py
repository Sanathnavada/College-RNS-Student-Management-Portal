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

import pandas as pd

@roles_required(ADMINISTRATOR)
@login_required
def add_staff_excel_dump_view(request):
    if request.method != "POST":
        return HttpResponse("METHOD NOT ALLOWED")
    else:
        try:
            excel_file = request.FILES.get('excel_file')
            df = pd.read_excel(excel_file)  # Read data from the Excel file

            with transaction.atomic():
                for index, row in df.iterrows():
                    first_name = row['first_name']
                    last_name = row['last_name']
                    username = row['username']
                    gender = row['gender']
                    email = row['email']
                    password = row['password']
                    department_id = row['department_id']
                    address = row['address']

                    user = CustomUser.objects.create_user(
                        password=password,
                        username=username,
                        first_name=first_name,
                        last_name=last_name,
                        email=email,
                        user_type=2,
                    )

                    staff = Staff.objects.create(
                        admin=user,
                        address=address,
                        gender=gender,
                        department_id=department_id
                    )

                messages.success(request, "ADDED STAFF DETAILS!")
                return HttpResponseRedirect("/add_staff")

        except Exception as e:
            with transaction.atomic():
                transaction.set_rollback(True)
                messages.error(request, "FAILED TO ADD STAFF DETAILS - " + str(e))
            return HttpResponseRedirect("/add_staff")

@roles_required(ADMINISTRATOR)
@login_required(login_url='login')
def add_student_excel_dump_view(request):
    if request.method != 'POST':
        return HttpResponse("METHOD NOT ALLOWED")

    try:
        excel_file = request.FILES.get('excel_file')
        df = pd.read_excel(excel_file)  # Read data from the Excel file

        with transaction.atomic():
            for index, row in df.iterrows():
                email = row['email']
                password = row['password']
                first_name = row['first_name']
                last_name = row['last_name']
                username = row['username']
                address = row['address']
                course_id = row['course_id']
                session_year_id_id = row['session_year_id_id']
                section = row['section']
                gender = row['gender']
                father_name = row['father_name']
                father_num = row['father_num']
                mother_name = row['mother_name']
                mother_num = row['mother_num']
                gaurdian_name = row['gaurdian_name']
                gaurdian_num = row['gaurdian_num']
                parent_or_gaurdian_email = row['parent_or_gaurdian_email']

                # Create a new user

                user = CustomUser.objects.create_user(
                        email=email,
                        password=password,
                        first_name=first_name,
                        last_name=last_name,
                        username=username,
                        user_type=3
                )
                # user.save()
                # Create a new student
                # try:
                student = Students.objects.create(
                        admin=user,
                        gender=gender,
                        section=section,
                        address=address,
                        course_id_id=course_id,
                        session_year_id_id=session_year_id_id,
                        father_name=father_name,
                        father_num=father_num,
                        mother_name=mother_name,
                        mother_num=mother_num,
                        gaurdian_name=gaurdian_name,
                        gaurdian_num=gaurdian_num,
                        parent_or_gaurdian_email=parent_or_gaurdian_email
                )
                # student.save()
                messages.success(request, "ADDED STUDENT DETAILS!")


        return redirect('/add_student')

    except Exception as e:
        messages.error(request, "FAILED TO ADD STUDENT - " + str(e))
        return redirect('/add_student')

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
@login_required
@require_POST
def excel_dump_view(request):
    if request.method == 'POST':
        file = request.FILES.get('file')
        if file is None:
            messages.error(request, 'Choose an Excel file to upload.')
            return HttpResponseRedirect('/add_results')
        
        try:
            with transaction.atomic():
                # Read the Excel file into a pandas DataFrame
                df = pd.read_excel(file, sheet_name='Sheet1')
                required = {'subject_code', 'usn', 'test1', 'test2', 'test3', 'final', 'attendance'}
                if not required.issubset(df.columns):
                    raise ValidationError('Missing columns: ' + ', '.join(sorted(required - set(df.columns))))

                # Iterate over the rows of the DataFrame and create TestScores objects
                for index, row in df.iterrows():
                    subject_code = row['subject_code']
                    subjects = get_object_or_404(Subjects, subject_code=subject_code, staff_id=request.user)
                    username = row['usn']
                    usernames = get_object_or_404(CustomUser, username=username, user_type='3', students__course_id=subjects.course_id)

                    form = ScoreForm({name: row[name] for name in ('test1', 'test2', 'test3', 'final', 'attendance')})
                    if not form.is_valid():
                        raise ValidationError(f'Row {index + 2}: {form.errors.as_text()}')
                    testscore = TestScores(
                        subject_code=subjects,
                        usn=usernames,
                        test1=form.cleaned_data['test1'],
                        test2=form.cleaned_data['test2'],
                        test3=form.cleaned_data['test3'],
                        final=form.cleaned_data['final'],
                        attendance=form.cleaned_data['attendance']
                    )
                    testscore.save()

            messages.success(request, "ADDED TEST SCORES!")
            return HttpResponseRedirect("/add_results")
            
        
        except Exception as e:
            with transaction.atomic():
                transaction.set_rollback(True)
                messages.error(request, "FAILED TO ADD TEST SCORES - " + str(e))
            return HttpResponseRedirect("/add_results")    
    
    else:
        return render(request, "staff_template/add_results_template.html")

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
