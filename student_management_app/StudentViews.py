from .permissions import roles_required, STUDENT
from django.shortcuts import render
from django.contrib import messages
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.db import transaction
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from .forms import StudentContactForm
import datetime
from student_management_app.models import *
from django.contrib.auth.decorators import login_required


@roles_required(STUDENT)
@login_required
def student_home(request):
    return render(request,"student_template/student_home_template.html")

@roles_required(STUDENT)
@login_required
def student_view_results(request):
    student = CustomUser.objects.get(id=request.user.id)
    test_scores = TestScores.objects.filter(usn_id=student)
    
    return render(request, "student_template/student_view_results.html", {"student": student, "test_scores": test_scores})

@roles_required(STUDENT)
@login_required
def student_apply_leave(request):
    student_obj = Students.objects.get(admin=request.user.id)
    leave_obj=StudentLeave.objects.filter(student=student_obj)
    return render(request,"student_template/student_apply_leave.html" ,{"leave_obj":leave_obj})

@roles_required(STUDENT)
@login_required
def student_apply_leave_save(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("student_apply_leave"))
    else:
        leave_date = request.POST.get("leave_date")
        leave_msg = request.POST.get("leave_msg")
        student_obj = Students.objects.get(admin=request.user.id)
        try:
            leave_report = StudentLeave(student=student_obj, leave_date=leave_date, leave_message=leave_msg, leave_status=0)
            leave_report.save()
            messages.success(request, "SUCCESSFULY SENT LEAVE APPLICATION!")
        except Exception as e:
            messages.error(request, f"FAILED TO SEND LEAVE APPLICATION! - {str(e)}")
        return HttpResponseRedirect(reverse("student_apply_leave"))

@roles_required(STUDENT)
@login_required
def student_feedback(request):
    student_obj=Students.objects.get(admin=request.user.id)
    feedback_obj=FeedbackStudent.objects.filter(student_id=student_obj)
    return render(request,"student_template/student_feedback.html" , {"feedback_obj":feedback_obj})

@roles_required(STUDENT)
@login_required
def student_send_feedback_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("student_feedback"))
    else:
        feedback_msg=request.POST.get("feedback_msg")

        student_obj=Students.objects.get(admin=request.user.id)
        try:
            feedback=FeedbackStudent(student_id=student_obj,feedback=feedback_msg,feedback_reply="")
            feedback.save()
            messages.success(request, "FEEDBACK SENT SUCCESSFULY")
            return HttpResponseRedirect(reverse("student_feedback"))
        except Exception as e:
            messages.error(request, "FAILED TO SEND FEEDBACK - " , str(e) )
            return HttpResponseRedirect(reverse("student_feedback"))
        
@roles_required(STUDENT)
@login_required      
def student_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    student=Students.objects.get(admin=user)
    return render(request,"student_template/student_profile.html" ,{"user":user,"student":student})

@roles_required(STUDENT)
@login_required
def student_edit_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    student=Students.objects.get(admin=user)
    return render(request,"student_template/student_edit_profile.html",{"user":user,"student":student})

@roles_required(STUDENT)
@login_required
@require_POST
def student_profile_save(request):
    student = Students.objects.get(admin=request.user)
    form = StudentContactForm(request.POST, instance=student)
    user = request.user
    try:
        if not form.is_valid():
            raise ValidationError(form.errors.as_text())
        password = request.POST.get('password')
        if password:
            validate_password(password, user)
        with transaction.atomic():
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            if password:
                user.set_password(password)
            user.save()
            form.save()
        if password:
            update_session_auth_hash(request, user)
        messages.success(request, 'Profile updated successfully.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return HttpResponseRedirect(reverse('student_edit_profile'))


# Keep the old route, but always update the signed-in student's profile.
edit_student_profile_save = student_profile_save


@roles_required(STUDENT)
@login_required
def cie_schedule(request):
    subjects = Subjects.objects.all()
    tests = TestDetails.objects.all()
    return render(request,"student_template/view_test_details.html",{"tests":tests, "subjects":subjects})
