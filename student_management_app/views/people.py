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
@login_required
def add_admin(request):
    courses = Courses.objects.all()
    return render(request,"hod_template/add_admin_template.html",{"courses":courses})

@roles_required(ADMINISTRATOR)
@login_required
def add_staff(request):
    courses = Courses.objects.all()
    return render(request,"hod_template/add_staff_template.html",{"courses":courses})

@roles_required(ADMINISTRATOR)
@login_required
def add_staff_form_save(request):
    if request.method != "POST":
        return HttpResponse("METHOD NOT ALLOWED")
    else:
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        username = request.POST.get("username")
        gender = request.POST.get('gender')
        email = request.POST.get("email")
        password = request.POST.get("password")
        department_id = request.POST.get("department_id")
        address = request.POST.get("address")
        try:
            with transaction.atomic():
                user = CustomUser.objects.create_user(
                    password=password,
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    user_type=2,
                )
                staff = Staff.objects.create(admin=user, address=address,gender=gender,department_id=department_id)
                messages.success(request, "ADDED STAFF DETAILS!")
                return HttpResponseRedirect("/add_staff")
        except Exception as e:
            with transaction.atomic():
                transaction.set_rollback(True)
                messages.error(request, "FAILED TO ADD STAFF DETAILS - " + str(e))
            return HttpResponseRedirect("/add_staff")

@roles_required(ADMINISTRATOR)
@login_required
def add_admin_form_save(request):
    if request.method != "POST":
        return HttpResponse("METHOD NOT ALLOWED")
    else:
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        username = request.POST.get("username")
        gender = request.POST.get('gender')
        email = request.POST.get("email")
        password = request.POST.get("password")
        department_id = request.POST.get("department_id")
        address = request.POST.get("address")
        try:
            with transaction.atomic():
                user = CustomUser.objects.create_user(
                    password=password,
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    user_type=1,
                    is_superuser = 1,
                )
                admin = AdminHOD.objects.create(admin=user, address=address,gender=gender,department_id=department_id)
                messages.success(request, "ADDED ADMIN DETAILS!")
                return HttpResponseRedirect("/add_admin")
        except Exception as e:
            with transaction.atomic():
                transaction.set_rollback(True)
                messages.error(request, "FAILED TO ADD ADMIN DETAILS - " + str(e))
            return HttpResponseRedirect("/add_admin")

@roles_required(ADMINISTRATOR)
@login_required
def add_student(request): 
    courses = Courses.objects.all()
    session_years = SessionYearModel.objects.all()
    return render(request,"hod_template/add_student_template.html",{"courses":courses, "session_years":session_years})

@roles_required(ADMINISTRATOR)
@login_required(login_url='login')
def add_student_form_save(request):
    if request.method != 'POST':
        return HttpResponse("METHOD NOT ALLOWED")

    email = request.POST.get('email')
    password = request.POST.get('password')
    first_name = request.POST.get('first_name')
    last_name = request.POST.get('last_name')
    username = request.POST.get('username')
    address = request.POST.get('address')
    course_id = request.POST.get('course_id')
    session_year_id_id = request.POST.get('session_year_id_id')
    section = request.POST.get('section')
    gender = request.POST.get('gender')
    father_name = request.POST.get('father_name')
    father_num = request.POST.get('father_num') or 0
    mother_name = request.POST.get('mother_name')
    mother_num = request.POST.get('mother_num') or 0
    gaurdian_name= request.POST.get('gaurdian_name')
    gaurdian_num = request.POST.get('gaurdian_num') or None
    parent_or_gaurdian_email = request.POST.get('parent_or_gaurdian_email')
    # Create a new user
    try:
        user = CustomUser.objects.create_user(email=email, password=password, first_name=first_name, last_name=last_name, username=username,user_type=3)
        user.save()
    except Exception as e:
        messages.error(request, "FAILED TO ADD STUDENT - " + str(e))
        return redirect('/add_student')
    # Create a new student
    try:
        student = Students.objects.create(admin=user, gender=gender, section=section, address=address, course_id_id=course_id, session_year_id_id=session_year_id_id,father_name=father_name,father_num=father_num,mother_name=mother_name,mother_num=mother_num,gaurdian_name=gaurdian_name,gaurdian_num=gaurdian_num,parent_or_gaurdian_email=parent_or_gaurdian_email)
        student.save()
        messages.success(request, "ADDED STUDENT DETAILS!")
    except Exception as e:
        user.delete()  # Delete the user created above
        messages.error(request, "FAILED TO ADD STUDENT - " + str(e))
        return redirect('/add_student')

    return redirect('/add_student')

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
@login_required    
def edit_staff(request,staff_id):  
    staff = get_object_or_404(Staff, admin=staff_id)
    courses = Courses.objects.all()
    return render(request,"hod_template/edit_staff_template.html",{"staff":staff,'courses':courses})

@roles_required(ADMINISTRATOR)
@login_required
def edit_student(request,student_id):  
    student = get_object_or_404(Students, admin=student_id)
    courses = Courses.objects.all()
    return render(request,"hod_template/edit_student_template.html",{"student":student, "courses":courses})

@roles_required(ADMINISTRATOR)
@login_required
def edit_admin(request, admin_id):
    admin = get_object_or_404(AdminHOD, admin=admin_id)
    return render(request, "hod_template/edit_admin_template.html", {"admin": admin})

@roles_required(ADMINISTRATOR)
@login_required  
def edit_admin_form(request):
    if request.method != 'POST':
        return HttpResponse("<h2>METHOD NOT PERMITTED</h2>")
    else:
        admin_id = request.POST.get('admin_id')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        username = request.POST.get('username')
        gender = request.POST.get('gender')
        address = request.POST.get("address")
        
        try:
            user = CustomUser.objects.get(id=admin_id)
            user.first_name=first_name
            user.last_name=last_name
            user.email=email
            user.username=username
            user.save()
            
            admin_model = get_object_or_404(AdminHOD, admin=admin_id)
            admin_model.address = address
            admin_model.gender = gender
            admin_model.save()
            
            messages.success(request,"SUCCESSFULY UPDATED THE DETAILS")
            return HttpResponseRedirect("/edit_admin/"+str(admin_id))
        except Exception as e:
            messages.error(request,"FAILED TO UPDATE THE DETAILS " +str(e))
            return HttpResponseRedirect("/edit_admin/"+str(admin_id))

@roles_required(ADMINISTRATOR)
@login_required
def edit_staff_form(request):
    if request.method != 'POST':
        return HttpResponse("<h2>METHOD NOT PERMITTED</h2>")
    else:
        staff_id = request.POST.get('staff_id')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        username = request.POST.get('username')
        gender = request.POST.get('gender')
        department_id = request.POST.get('department_id')
        address = request.POST.get("address")
        
        try:
            user = CustomUser.objects.get(id=staff_id)
            user.first_name=first_name
            user.last_name=last_name
            user.email=email
            user.username=username
            user.save()
            
            staff_model = get_object_or_404(Staff, admin=staff_id)
            staff_model.address = address
            staff_model.gender = gender
            staff_model.department_id = department_id
            staff_model.save()
            
            messages.success(request,"SUCCESSFULY UPDATED THE DETAILS")
            return HttpResponseRedirect("/edit_staff/"+staff_id)
        except Exception as e:
            messages.error(request,"FAILED TO UPDATE THE DETAILS " +str(e))
            return HttpResponseRedirect("/edit_staff/"+staff_id) 

@roles_required(ADMINISTRATOR)
@login_required
def edit_student_form(request):
    if request.method != 'POST':
        return HttpResponse("<h2>METHOD NOT PERMITTED</h2>")
    else:
        student_id = request.POST.get('student_id')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        username = request.POST.get('username')
        address = request.POST.get("address")
        course = request.POST.get("course")
        gender = request.POST.get("gender")
        session_start_year = request.POST.get('session_start_year')
        session_end_year = request.POST.get('session_end_year')
        father_name = request.POST.get('father_name')
        father_num = request.POST.get('father_num') or 0
        mother_name = request.POST.get('mother_name')
        mother_num = request.POST.get('mother_num') or 0
        gaurdian_name= request.POST.get('gaurdian_name')
        gaurdian_num = request.POST.get('gaurdian_num') or None
        parent_or_gaurdian_email = request.POST.get('parent_or_gaurdian_email')
            
        try:
            user = CustomUser.objects.get(id=student_id)
            user.first_name=first_name
            user.last_name=last_name
            user.email=email
            user.username=username
            user.save()
             
            student_model = get_object_or_404(Students, admin=student_id)
            student_model.address = address
            student_model.course = course
            student_model.gender = gender
            student_model.session_start_year = session_start_year
            student_model.session_end_year = session_end_year
            student_model.father_name = father_name
            student_model.father_num = father_num
            student_model.mother_name = mother_name
            student_model.mother_num = mother_num
            student_model.gaurdian_name = gaurdian_name
            student_model.gaurdian_num = gaurdian_num
            student_model.parent_or_gaurdian_email = parent_or_gaurdian_email
            
            student_model.save()
            
            messages.success(request,"SUCCESSFULY UPDATED THE DETAILS")
            return HttpResponseRedirect("/edit_student/"+student_id)
        except Exception as e:
            messages.error(request,"FAILED TO UPDATE THE DETAILS "+str(e))
            return HttpResponseRedirect("/edit_student/"+student_id) 

@roles_required(ADMINISTRATOR)
@login_required   
def hod_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    hod=AdminHOD.objects.get(admin=user)
    return render(request,"hod_template/hod_profile.html",{"user":user,"hod":hod})

@roles_required(ADMINISTRATOR)
@login_required
def edit_hod_profile_form(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("edit_hod_profile_form"))
    else:
        first_name=request.POST.get("first_name")
        last_name=request.POST.get("last_name")
        email = request.POST.get("email")
        gender = request.POST.get("gender")
        department_id = request.POST.get("department_id")
        address = request.POST.get("address"),
        try:
            user=CustomUser.objects.get(id=request.user.id)
            user.first_name=first_name
            user.last_name=last_name
            user.email = email
            
            hod = AdminHOD.objects.get(admin=user)
            hod.gender = gender
            hod.department_id = department_id
            hod.address = address
            
            user.save()
            hod.save()

            messages.success(request, "SUCCESSFULY UPDATED DETAILS!")
            return HttpResponseRedirect(reverse("hod_edit_profile"))
        except Exception as e:
            messages.error(request, "FAILED TO UPDATE DETAILS - " +str(e))
            return HttpResponseRedirect(reverse("hod_edit_profile")) 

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

@roles_required(FACULTY)
@login_required
def staff_profile_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("staff_profile"))
    else:
        first_name=request.POST.get("first_name")
        last_name=request.POST.get("last_name")
        password=request.POST.get("password")
        address=request.POST.get("address")
        try:
            customuser=CustomUser.objects.get(id=request.user.id)
            customuser.first_name=first_name
            customuser.last_name=last_name
            if password!=None and password!="":
                customuser.set_password(password)
            customuser.save()
            if password:
                update_session_auth_hash(request, customuser)

            staff=Staff.objects.get(admin=customuser)
            staff.address=address
            staff.save()
            messages.success(request, "Successfully Updated Profile")
            return HttpResponseRedirect(reverse("staff_profile"))
        except:
            messages.error(request, "Failed to Update Profile")
            return HttpResponseRedirect(reverse("staff_profile"))   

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

@roles_required(STUDENT)
@login_required
@require_POST
def student_profile_save(request):
    student = Students.objects.get(admin=request.user)
    form = StudentContactForm(request.POST, instance=student)
    user = request.user
    try:
        if not form.is_valid():
            raise ValidationError(form.errors.as_text())
        password = request.POST.get('password')
        if password:
            validate_password(password, user)
        with transaction.atomic():
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            if password:
                user.set_password(password)
            user.save()
            form.save()
        if password:
            update_session_auth_hash(request, user)
        messages.success(request, 'Profile updated successfully.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return HttpResponseRedirect(reverse('student_edit_profile'))

edit_student_profile_save = student_profile_save
