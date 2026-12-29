"""Student/faculty applications and administrator decisions."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ..forms import LeaveApplicationForm
from ..models import Staff, StaffLeave, StudentLeave, Students
from ..permissions import ADMINISTRATOR, FACULTY, STUDENT, roles_required


def _application(request, role, save=False):
    profile_type, model, relation, prefix = (
        (Students, StudentLeave, "student", "student")
        if role == STUDENT
        else (Staff, StaffLeave, "staff_id", "staff")
    )
    profile = get_object_or_404(profile_type, admin=request.user)
    if save:
        form = LeaveApplicationForm(
            {
                "leave_date": request.POST.get("leave_date"),
                "reason": request.POST.get("leave_msg")
                or request.POST.get("leave_message"),
            }
        )
        if form.is_valid():
            model.objects.create(
                **{relation: profile},
                leave_date=form.cleaned_data["leave_date"].isoformat(),
                leave_message=form.cleaned_data["reason"],
                leave_status=0,
            )
            messages.success(request, "Leave application submitted.")
        else:
            messages.error(request, form.errors.as_text())
        return redirect(prefix + "_apply_leave")
    context = {
        "leave_obj" if role == STUDENT else "leave_data": model.objects.filter(
            **{relation: profile}
        ).order_by("-id")
    }
    return render(request, "portal/leave/" + prefix + "_apply_leave.html", context)


@roles_required(STUDENT)
def student_apply_leave(request):
    return _application(request, STUDENT, request.method == "POST")


@roles_required(STUDENT)
@require_POST
def student_apply_leave_save(request):
    return _application(request, STUDENT, True)


@roles_required(FACULTY)
def staff_apply_leave(request):
    return _application(request, FACULTY, request.method == "POST")


@roles_required(FACULTY)
@require_POST
def staff_apply_leave_save(request):
    return _application(request, FACULTY, True)


@roles_required(ADMINISTRATOR)
def student_leave_status(request):
    return render(
        request,
        "portal/leave/student_leave_status.html",
        {"leaves": StudentLeave.objects.select_related("student__admin").all()},
    )


@roles_required(ADMINISTRATOR)
def staff_leave_status(request):
    return render(
        request,
        "portal/leave/staff_leave_status.html",
        {"leaves": StaffLeave.objects.select_related("staff_id__admin").all()},
    )


def _decide(model, pk, status, destination):
    record = get_object_or_404(model, pk=pk)
    record.leave_status = status
    record.save(update_fields=["leave_status"])
    return redirect(destination)


@roles_required(ADMINISTRATOR)
@require_POST
def approve_student_leave(request, leave_id):
    return _decide(StudentLeave, leave_id, 1, "student_leave_status")


@roles_required(ADMINISTRATOR)
@require_POST
def disapprove_student_leave(request, leave_id):
    return _decide(StudentLeave, leave_id, 2, "student_leave_status")


@roles_required(ADMINISTRATOR)
@require_POST
def approve_staff_leave(request, leave_id):
    return _decide(StaffLeave, leave_id, 1, "staff_leave_status")


@roles_required(ADMINISTRATOR)
@require_POST
def disapprove_staff_leave(request, leave_id):
    return _decide(StaffLeave, leave_id, 2, "staff_leave_status")
