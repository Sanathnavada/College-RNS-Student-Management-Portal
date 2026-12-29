from ..services.imports import import_people
from ..services.people import person_forms, save_person
from django.contrib import messages

from django.contrib.auth import update_session_auth_hash

from django.contrib.auth.decorators import login_required

from django.contrib.auth.password_validation import validate_password

from django.core.exceptions import ValidationError

from django.db import transaction

from django.http import HttpResponse, HttpResponseRedirect, JsonResponse

from django.shortcuts import get_object_or_404, redirect, render

from django.urls import reverse

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import require_POST

from ..permissions import roles_required, ADMINISTRATOR, FACULTY, STUDENT

from ..models import CustomUser, Courses, SessionYearModel, AdminHOD, Staff, Students, Subjects

from ..forms import StudentContactForm

@roles_required(ADMINISTRATOR)
@login_required
def admin_home(request):
    return render(request,"hod_template/home_content.html")

@roles_required(ADMINISTRATOR)
def add_admin(request):
    return _person_form(request, role='1')

@roles_required(ADMINISTRATOR)
def add_staff(request):
    return _person_form(request, role='2')

@roles_required(ADMINISTRATOR)
@require_POST
def add_staff_form_save(request):
    return _person_form(request, role='2')

@roles_required(ADMINISTRATOR)
@require_POST
def add_admin_form_save(request):
    return _person_form(request, role='1')

@roles_required(ADMINISTRATOR)
def add_student(request):
    return _person_form(request, role='3')

@roles_required(ADMINISTRATOR)
@require_POST
def add_student_form_save(request):
    return _person_form(request, role='3')

@roles_required(ADMINISTRATOR)
@login_required
def manage_admin(request):
    admins = AdminHOD.objects.all()
    return render(request,"hod_template/manage_admin_template.html",{ "admins":admins})  

@roles_required(ADMINISTRATOR)
@login_required
def manage_staff(request):
    department = request.POST.get('department')
    staffs = Staff.objects.filter(department__course_name=department)
    return render(request, "hod_template/manage_staff_template.html", {"staffs": staffs})

@roles_required(ADMINISTRATOR)
@login_required
def get_students_list(request):
    departments = Courses.objects.all()
    students = Students.objects.all()
    session_years = SessionYearModel.objects.all()
    return render(request,"hod_template/get_students_template.html",{"students":students , "departments":departments,"session_years":session_years})

@roles_required(ADMINISTRATOR)
@login_required
def manage_students(request):
    department = request.POST.get('department')
    sessionyear = request.POST.get('session_year_id_id')
    students = Students.objects.filter(course_id__course_name=department, session_year_id=sessionyear)
    departments = Courses.objects.all()
    session_years = SessionYearModel.objects.all()
    return render(request, "hod_template/manage_student_template.html", {"students": students, "departments": departments, "session_years": session_years, "selected_department": department, "selected_session_year": sessionyear})

@roles_required(ADMINISTRATOR)
@login_required
def get_staff_list(request):
    departments = Courses.objects.all()
    return render(request,"hod_template/get_staff_template.html",{"departments":departments})

@roles_required(ADMINISTRATOR)
def edit_staff(request, staff_id):
    user = get_object_or_404(CustomUser, pk=staff_id, user_type='2')
    return _person_form(request, role='2', user=user)

@roles_required(ADMINISTRATOR)
def edit_student(request, student_id):
    user = get_object_or_404(CustomUser, pk=student_id, user_type='3')
    return _person_form(request, role='3', user=user)

@roles_required(ADMINISTRATOR)
def edit_admin(request, admin_id):
    user = get_object_or_404(CustomUser, pk=admin_id, user_type='1')
    return _person_form(request, role='1', user=user)

@roles_required(ADMINISTRATOR)
@require_POST
def edit_admin_form(request):
    user = get_object_or_404(CustomUser, pk=request.POST.get('admin_id'), user_type='1')
    return _person_form(request, role='1', user=user)

@roles_required(ADMINISTRATOR)
@require_POST
def edit_staff_form(request):
    user = get_object_or_404(CustomUser, pk=request.POST.get('staff_id'), user_type='2')
    return _person_form(request, role='2', user=user)

@roles_required(ADMINISTRATOR)
@require_POST
def edit_student_form(request):
    user = get_object_or_404(CustomUser, pk=request.POST.get('student_id'), user_type='3')
    return _person_form(request, role='3', user=user)

@roles_required(ADMINISTRATOR)
@login_required   
def hod_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    hod=AdminHOD.objects.get(admin=user)
    return render(request,"hod_template/hod_profile.html",{"user":user,"hod":hod})

@roles_required('1')
@require_POST
def edit_hod_profile_form(request):
    try:
        user, _ = save_person(request.POST, role='1', user=request.user, self_service=True)
        if request.POST.get('password'):
            update_session_auth_hash(request, user)
        messages.success(request, 'Profile updated successfully.')
    except ValidationError as error:
        messages.error(request, '; '.join(error.messages))
    return redirect('hod_edit_profile')

@roles_required(ADMINISTRATOR)
@login_required
def hod_edit_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    hod=AdminHOD.objects.get(admin=user)
    return render(request,"hod_template/hod_edit_profile.html" ,{"user":user,"hod":hod})

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
@csrf_protect
@transaction.atomic
def delete_staff(request):
    staff_id = request.POST.get('staff_id')
    try:
        # Get the staff member
        staff = Staff.objects.get(id=staff_id)
        
        # Get the associated user
        user = CustomUser.objects.get(id=staff.admin.id)

        # Delete the staff member
        user.delete()

        messages.success(request,"SUCCESSFULY DELETED THE DETAILS")
        return HttpResponseRedirect("/get_staff_list")
    except Staff.DoesNotExist:
        return JsonResponse({'message': f'Staff member with id {staff_id} does not exist.'}, status=404)
    except CustomUser.DoesNotExist:
        return JsonResponse({'message': f'CustomUser for staff member with id {staff_id} does not exist.'}, status=404)
    except Exception as e:
        messages.error(request,"FAILED TO DELETE THE DETAILS " +str(e))
        return HttpResponseRedirect("/get_staff_list")

@roles_required(ADMINISTRATOR)
@login_required
def delete_staff_confirm(request,staff_id):
    staff = get_object_or_404(Staff, admin=staff_id)
    courses = Courses.objects.all()
    return render(request,"hod_template/delete_staff_template.html",{"staff":staff,"courses":courses})

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
@csrf_protect
@transaction.atomic
def delete_student(request):
    student_id = request.POST.get('student_id')
    try:
        # Get the student
        student = Students.objects.get(id=student_id)
        
        # Get the associated user
        user = CustomUser.objects.get(id=student.admin.id)

        # Delete the student
        user.delete()

        messages.success(request,"SUCCESSFULY DELETED THE DETAILS")
        return HttpResponseRedirect("/get_students_list")
    except Students.DoesNotExist:
        return JsonResponse({'message': f'Student with id {student_id} does not exist.'}, status=404)
    except CustomUser.DoesNotExist:
        return JsonResponse({'message': f'CustomUser for staff member with id {student_id} does not exist.'}, status=404)
    except Exception as e:
        messages.error(request,"FAILED TO DELETE THE DETAILS " +str(e))
        return HttpResponseRedirect("/get_students_list")

@roles_required(ADMINISTRATOR)
@login_required
def delete_student_confirm(request,student_id):
    student = get_object_or_404(Students, admin=student_id)
    courses = Courses.objects.all()
    return render(request,"hod_template/delete_student_template.html",{"student":student,"courses":courses})

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
@csrf_protect
@transaction.atomic
def delete_admin_hod(request):
    admin_hod_id = request.POST.get('admin_id')
    try:
        admin_hod = AdminHOD.objects.get(id=admin_hod_id)
        admin_user = CustomUser.objects.get(id=admin_hod.admin_id)
    except (AdminHOD.DoesNotExist, CustomUser.DoesNotExist):
        return JsonResponse({"error": "AdminHOD not found"}, status=404)
    
    if admin_user.pk == request.user.pk:
        messages.error(request, 'You cannot delete your own admin account.')
        return HttpResponseRedirect('/manage_admin')

    # Delete the AdminHOD instance
    admin_user.delete()
    
    messages.success(request, 'Admin deleted successfully.')
    return HttpResponseRedirect('/manage_admin')

@roles_required(ADMINISTRATOR)
@login_required
def delete_admin_hod_confirm(request,admin_id):
    admin_hod = get_object_or_404(AdminHOD, admin=admin_id)
    return render(request,"hod_template/delete_admin_template.html",{"admin_hod":admin_hod})

@roles_required(FACULTY)
@login_required
def staff_home(request):
    return render(request,"staff_template/staff_home_template.html")

@roles_required(FACULTY)
@login_required
def get_students(request):
    subject = get_object_or_404(Subjects, id=request.POST.get('subject'), staff_id=request.user)
    session = get_object_or_404(SessionYearModel, id=request.POST.get('session_year'))
    students = Students.objects.filter(course_id=subject.course_id, session_year_id=session).select_related('admin')
    return JsonResponse([{'id': student.admin.id, 'name': student.admin.get_full_name()} for student in students], safe=False)

@roles_required(FACULTY)
@login_required
def staff_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    staff=Staff.objects.get(admin=user)
    return render(request,"staff_template/staff_profile.html",{"user":user,"staff":staff})

@roles_required('2')
@require_POST
def staff_profile_save(request):
    try:
        user, _ = save_person(request.POST, role='2', user=request.user, self_service=True)
        if request.POST.get('password'):
            update_session_auth_hash(request, user)
        messages.success(request, 'Profile updated successfully.')
    except ValidationError as error:
        messages.error(request, '; '.join(error.messages))
    return redirect('staff_profile')

@roles_required(FACULTY)
@login_required
def staff_edit_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    staff=Staff.objects.get(admin=user)
    return render(request,"staff_template/staff_edit_profile.html",{"user":user,"staff":staff})      

@roles_required(STUDENT)
@login_required
def student_home(request):
    return render(request,"student_template/student_home_template.html")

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

@roles_required('3')
@require_POST
def student_profile_save(request):
    try:
        user, _ = save_person(request.POST, role='3', user=request.user, self_service=True)
        if request.POST.get('password'):
            update_session_auth_hash(request, user)
        messages.success(request, 'Profile updated successfully.')
    except ValidationError as error:
        messages.error(request, '; '.join(error.messages))
    return redirect('student_edit_profile')

edit_student_profile_save = student_profile_save


def _person_form(request, *, role, user=None):
    label = {'1':'administrator','2':'faculty','3':'student'}[role]
    account, detail = person_forms(request.POST if request.method == 'POST' else None, role=role, user=user)
    if request.method == 'POST':
        try:
            save_person(request.POST, role=role, user=user)
            messages.success(request, 'Details saved successfully.')
            return redirect({'1':'manage_admin','2':'get_staff_list','3':'get_students_list'}[role])
        except ValidationError as error:
            messages.error(request, '; '.join(error.messages))
    return render(request, 'shared/person_form.html', {'account_form':account,'profile_form':detail,
                  'person_label':label,'editing':user is not None,'allow_import':user is None and role != '1',
                  'import_route':'add_student_excel_dump_view' if role == '3' else 'add_staff_excel_dump_view'})


@roles_required(ADMINISTRATOR)
@require_POST
def add_student_excel_dump_view(request):
    return _import_people(request, role='3', destination='add_student')


@roles_required(ADMINISTRATOR)
@require_POST
def add_staff_excel_dump_view(request):
    return _import_people(request, role='2', destination='add_staff')


def _import_people(request, *, role, destination):
    try:
        count = import_people(request.FILES.get('excel_file'), role=role)
        messages.success(request, f'Imported {count} accounts.')
    except ValidationError as error:
        messages.error(request, '; '.join(error.messages))
    return redirect(destination)
