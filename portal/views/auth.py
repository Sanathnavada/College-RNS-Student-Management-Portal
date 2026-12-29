from django.contrib.auth.decorators import login_required
from django.contrib import messages

from django.contrib.auth import authenticate, login, logout

from django.http import HttpResponse, HttpResponseRedirect

from django.shortcuts import render, redirect

from django.views.decorators.http import require_POST

def showloginpage(request):
    return render(request,"portal/auth/login.html")

def doLogin(request):
    if request.method != 'POST':
        return HttpResponse("<h2>Method not allowed</h2>")
    else:
        user = authenticate(request,username=request.POST.get("email"),password = request.POST.get("password"))
        if user!=None:
            login(request,user)
            if user.user_type=="1":
                return redirect('portal:profile')
            elif user.user_type=="2":
                return redirect('portal:profile')
            else:
                return redirect('portal:profile')
        else:
            messages.error(request,"Invalid Login Credentials")
            return HttpResponseRedirect("/")

@login_required
def getuserdetails(request):
    if request.user!=None:
        return HttpResponse("User : "+request.user.email + " usertype : " + request.user.user_type)
    else:
        return HttpResponse("Please Login First")

@login_required
@require_POST
def logout_user(request):
    logout(request)
    return HttpResponseRedirect("/")


def login_view(request):
    return doLogin(request) if request.method=='POST' else showloginpage(request)
