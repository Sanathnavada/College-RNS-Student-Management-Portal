"""Legacy global login gate; role decisions are made explicitly by each view."""
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin

class LoginCheckMiddleWare(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.user.is_authenticated and request.path not in {reverse('show_login'), reverse('do_login')}:
            return redirect('show_login')
