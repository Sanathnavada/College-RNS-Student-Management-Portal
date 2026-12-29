from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST


def show_login(request):
    return render(request, "portal/auth/login.html")


def login_submit(request):
    if request.method != "POST":
        return HttpResponse("<h2>Method not allowed</h2>", status=405)
    user = authenticate(
        request,
        username=request.POST.get("email"),
        password=request.POST.get("password"),
    )
    if user is None:
        messages.error(request, "Invalid Login Credentials")
        return redirect("show_login")
    login(request, user)
    return redirect("portal:profile")


@login_required
def user_details(request):
    return HttpResponse(
        f"User : {request.user.email} usertype : {request.user.user_type}"
    )


@login_required
@require_POST
def logout_user(request):
    logout(request)
    return HttpResponseRedirect("/")


def login_view(request):
    return login_submit(request) if request.method == "POST" else show_login(request)
