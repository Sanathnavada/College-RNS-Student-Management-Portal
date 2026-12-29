from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.http import HttpResponse, HttpResponseRedirect

from django.shortcuts import get_object_or_404, render

from django.urls import reverse

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import require_POST

from ..permissions import roles_required, ADMINISTRATOR, FACULTY, STUDENT

from ..models import Staff, Students, FeedbackStudent, FeedbackStaff

@roles_required(ADMINISTRATOR)
@login_required        
def replyto_staff_feedback(request):
    staff_feedback = FeedbackStaff.objects.all()
    return render(request,"hod_template/replyto_staff_feedback.html",{"staff_feedback":staff_feedback})  

@roles_required(ADMINISTRATOR)
@login_required
def replyto_student_feedback(request):
    student_feedback = FeedbackStudent.objects.all()
    return render(request,"hod_template/replyto_student_feedback.html",{"student_feedback":student_feedback})

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
@csrf_protect
def student_feedback_reply_msg(request):
    feedback_id = request.POST.get("id")
    feedback_message=request.POST.get("message")

    try:
        feedback=FeedbackStudent.objects.get(id=feedback_id)
        feedback.feedback_reply=feedback_message
        feedback.save()
        return HttpResponse("True")
    except:
        return HttpResponse("False")

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
@csrf_protect
def staff_feedback_reply_msg(request):
    feedback_id=request.POST.get("id")
    feedback_message=request.POST.get("message")

    try:
        feedback=FeedbackStaff.objects.get(id=feedback_id)
        feedback.feedback_reply=feedback_message
        feedback.save()
        return HttpResponse("True")
    except:
        return HttpResponse("False")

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
def staff_feedback(request):
    staff_obj = Staff.objects.get(admin=request.user.id)
    feedback_obj = FeedbackStaff.objects.filter(staff_id=staff_obj)
    return render(request,"staff_template/staff_feedback.html",{"feedback_obj":feedback_obj})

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
