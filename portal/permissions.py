"""Explicit business-role authorization, independent of Python module locations."""

from functools import wraps

from django.http import HttpResponseForbidden
from django.shortcuts import redirect

ADMINISTRATOR = "1"
FACULTY = "2"
STUDENT = "3"


def roles_required(*roles):
    def decorate(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("show_login")
            if str(request.user.user_type) not in roles:
                return HttpResponseForbidden("You do not have access to this page.")
            return view(request, *args, **kwargs)

        wrapped.allowed_roles = tuple(roles)
        return wrapped

    return decorate
