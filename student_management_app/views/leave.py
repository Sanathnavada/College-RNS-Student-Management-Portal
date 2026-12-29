from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.http import HttpResponseRedirect, HttpRequest

from django.shortcuts import get_object_or_404, render

from django.urls import reverse

from django.views.decorators.http import require_POST

from ..permissions import roles_required, ADMINISTRATOR, FACULTY, STUDENT

from ..models import Staff, Students, StudentLeave, StaffLeave

@roles_required(ADMINISTRATOR)
@login_required    
def student_leave_status(request):
    leaves=StudentLeave.objects.all()
    return render(request,"hod_template/student_leave_status.html",{"leaves":leaves})

@roles_required(ADMINISTRATOR)
@login_required
def staff_leave_status(request):
    leaves=StaffLeave.objects.all()
    return render(request,"hod_template/staff_leave_status.html",{"leaves":leaves})

@roles_required(ADMINISTRATOR)
@login_required  
@require_POST
def approve_student_leave(request,leave_id):
    leave=get_object_or_404(StudentLeave, id=leave_id)
    leave.leave_status=1
    leave.save()
    return HttpResponseRedirect(reverse("student_leave_status"))

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
def disapprove_student_leave(request,leave_id):
    leave=get_object_or_404(StudentLeave, id=leave_id)
    leave.leave_status=2
    leave.save()
    return HttpResponseRedirect(reverse("student_leave_status"))

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
def approve_staff_leave(request,leave_id):
    leave=get_object_or_404(StaffLeave, id=leave_id)
    leave.leave_status=1
    leave.save()
    return HttpResponseRedirect(reverse("staff_leave_status"))

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
def disapprove_staff_leave(request,leave_id):
    leave=get_object_or_404(StaffLeave, id=leave_id)
    leave.leave_status=2
    leave.save()
    return HttpResponseRedirect(reverse("staff_leave_status"))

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
def staff_apply_leave(request):
    staff_obj = Staff.objects.get(admin=request.user.id)
    leave_data = StaffLeave.objects.filter(staff_id=staff_obj)
    return render(request,"staff_template/staff_apply_leave.html",{"leave_data":leave_data})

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
