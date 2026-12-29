"""Role-scoped feedback histories and protected administrator replies."""

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ..forms import FeedbackForm
from ..models import FeedbackStaff, FeedbackStudent, Staff, Students
from ..permissions import ADMINISTRATOR, FACULTY, STUDENT, roles_required


def _feedback(request, role, save=False):
    profile_type, model, relation, prefix = (
        (Students, FeedbackStudent, "student_id", "student")
        if role == STUDENT
        else (Staff, FeedbackStaff, "staff_id", "staff")
    )
    profile = get_object_or_404(profile_type, admin=request.user)
    if save:
        form = FeedbackForm({"message": request.POST.get("feedback_msg")})
        if form.is_valid():
            model.objects.create(
                **{relation: profile},
                feedback=form.cleaned_data["message"],
                feedback_reply="",
            )
            messages.success(request, "Feedback submitted.")
        else:
            messages.error(request, form.errors.as_text())
        return redirect(prefix + "_feedback")
    return render(
        request,
        "portal/feedback/" + prefix + "_feedback.html",
        {"feedback_obj": model.objects.filter(**{relation: profile}).order_by("-id")},
    )


@roles_required(STUDENT)
def student_feedback(request):
    return _feedback(request, STUDENT, request.method == "POST")


@roles_required(STUDENT)
@require_POST
def student_send_feedback_save(request):
    return _feedback(request, STUDENT, True)


@roles_required(FACULTY)
def staff_feedback(request):
    return _feedback(request, FACULTY, request.method == "POST")


@roles_required(FACULTY)
@require_POST
def staff_send_feedback_save(request):
    return _feedback(request, FACULTY, True)


@roles_required(ADMINISTRATOR)
def replyto_student_feedback(request):
    return render(
        request,
        "portal/feedback/replyto_student_feedback.html",
        {
            "student_feedback": FeedbackStudent.objects.select_related(
                "student_id__admin"
            ).all()
        },
    )


@roles_required(ADMINISTRATOR)
def replyto_staff_feedback(request):
    return render(
        request,
        "portal/feedback/replyto_staff_feedback.html",
        {
            "staff_feedback": FeedbackStaff.objects.select_related(
                "staff_id__admin"
            ).all()
        },
    )


def _reply(request, model):
    form = FeedbackForm({"message": request.POST.get("message")})
    if not form.is_valid():
        return HttpResponse("False", status=400)
    item = get_object_or_404(model, pk=request.POST.get("id"))
    item.feedback_reply = form.cleaned_data["message"]
    item.save(update_fields=["feedback_reply"])
    return HttpResponse("True")


@roles_required(ADMINISTRATOR)
@require_POST
def student_feedback_reply_msg(request):
    return _reply(request, FeedbackStudent)


@roles_required(ADMINISTRATOR)
@require_POST
def staff_feedback_reply_msg(request):
    return _reply(request, FeedbackStaff)
