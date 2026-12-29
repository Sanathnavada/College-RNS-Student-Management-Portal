from .permissions import roles_required, FACULTY
import json
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from student_management_app import serializers
from student_management_app.models import *
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError
from .forms import ScoreForm
from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from . serializers import *
from student_management_app.models import *
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import render, get_object_or_404, HttpResponseRedirect, reverse
from django.contrib import messages
from django.http import HttpRequest
from .models import Staff, StaffLeave
from django.db import transaction
#import xlrd
from django.shortcuts import get_object_or_404

@roles_required(FACULTY)
@login_required
def staff_home(request):
    return render(request,"staff_template/staff_home_template.html")


@roles_required(FACULTY)
@login_required
def get_students(request):
    subject = get_object_or_404(Subjects, id=request.POST.get('subject'), staff_id=request.user)
    session = get_object_or_404(SessionYearModel, id=request.POST.get('session_year'))
    students = Students.objects.filter(course_id=subject.course_id, session_year_id=session).select_related('admin')
    return JsonResponse([{'id': student.admin.id, 'name': student.admin.get_full_name()} for student in students], safe=False)



@roles_required(FACULTY)
@login_required
def staff_apply_leave_save(request: HttpRequest):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("staff_apply_leave"))
    else:
        leave_date = request.POST.get("leave_date")
        leave_msg = request.POST.get("leave_message")
        print(f"request.user.id: {request.user.id}")
        staff_obj = get_object_or_404(Staff, admin=request.user.id)
        print(f"staff_obj: {staff_obj}")
        try:
            leave_report = StaffLeave(
                staff_id=staff_obj,
                leave_date=leave_date,
                leave_message=leave_msg,
                leave_status=0,
            )
            leave_report.save()
            messages.success(request, "LEAVE APPLICATION SENT")
            return HttpResponseRedirect(reverse("staff_apply_leave"))
        except Exception as e:
            messages.error(request, f"LEAVE APPLICATION FAILED - {str(e)}")
            return HttpResponseRedirect(reverse("staff_apply_leave"))
 
     
@roles_required(FACULTY)
@login_required   
def staff_send_feedback_save(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("staff_feedback"))
    else:
        feedback_msg = request.POST.get("feedback_msg")
        print(f"request.user.id: {request.user.id}")
        staff_obj = get_object_or_404(Staff, admin=request.user.id)
        print(f"staff_obj: {staff_obj}")
        try:
            feedback = FeedbackStaff(
                staff_id=staff_obj,
                feedback=feedback_msg,
                feedback_reply=""  
            )
            feedback.save()
            messages.success(request, "FEEDBACK SUCCESSFULY SENT!")
            return HttpResponseRedirect(reverse("staff_feedback"))
        except Exception as e:
            messages.error(request, f"FAILED TO SEND FEEDBACK - {str(e)}")
            return HttpResponseRedirect(reverse("staff_feedback"))
    

@roles_required(FACULTY)
@login_required
def staff_apply_leave(request):
    staff_obj = Staff.objects.get(admin=request.user.id)
    leave_data = StaffLeave.objects.filter(staff_id=staff_obj)
    return render(request,"staff_template/staff_apply_leave.html",{"leave_data":leave_data})
  
  
@roles_required(FACULTY)
@login_required   
def staff_feedback(request):
    staff_obj = Staff.objects.get(admin=request.user.id)
    feedback_obj = FeedbackStaff.objects.filter(staff_id=staff_obj)
    return render(request,"staff_template/staff_feedback.html",{"feedback_obj":feedback_obj})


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
def staff_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    staff=Staff.objects.get(admin=user)
    return render(request,"staff_template/staff_profile.html",{"user":user,"staff":staff})


@roles_required(FACULTY)
@login_required
def staff_profile_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("staff_profile"))
    else:
        first_name=request.POST.get("first_name")
        last_name=request.POST.get("last_name")
        password=request.POST.get("password")
        address=request.POST.get("address")
        try:
            customuser=CustomUser.objects.get(id=request.user.id)
            customuser.first_name=first_name
            customuser.last_name=last_name
            if password!=None and password!="":
                customuser.set_password(password)
            customuser.save()
            if password:
                update_session_auth_hash(request, customuser)

            staff=Staff.objects.get(admin=customuser)
            staff.address=address
            staff.save()
            messages.success(request, "Successfully Updated Profile")
            return HttpResponseRedirect(reverse("staff_profile"))
        except:
            messages.error(request, "Failed to Update Profile")
            return HttpResponseRedirect(reverse("staff_profile"))   


@roles_required(FACULTY)
@login_required
def staff_edit_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    staff=Staff.objects.get(admin=user)
    return render(request,"staff_template/staff_edit_profile.html",{"user":user,"staff":staff})      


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

        
    
