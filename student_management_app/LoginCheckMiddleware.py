from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin


class LoginCheckMiddleWare(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        public_paths = {reverse('show_login'), reverse('do_login')}
        if not request.user.is_authenticated:
            if request.path not in public_paths:
                return redirect('show_login')
            return None
        role_modules = {
            '1': 'student_management_app.HodViews',
            '2': 'student_management_app.StaffViews',
            '3': 'student_management_app.StudentViews',
        }
        module = view_func.__module__
        if module == 'student_management_app.views':
            return None
        if module != role_modules.get(str(request.user.user_type)):
            return HttpResponseForbidden('You do not have access to this page.')
