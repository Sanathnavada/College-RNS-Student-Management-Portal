from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.db import transaction

from django.http import HttpResponse, HttpResponseRedirect, JsonResponse

from django.shortcuts import get_object_or_404, render

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import require_POST

from rest_framework import status

from rest_framework.decorators import api_view

from rest_framework.response import Response

from ..permissions import roles_required, ADMINISTRATOR

from ..models import CustomUser, Courses, SessionYearModel, Subjects

from ..serializers import CourseSerializer, SessionYearSerializer

@roles_required(ADMINISTRATOR)
@login_required
def add_course(request):
    return render(request,"hod_template/add_course_template.html")

@roles_required(ADMINISTRATOR)
@login_required
def add_subject(request):
    courses = Courses.objects.all()
    staffs = CustomUser.objects.filter(user_type=2)
    return render(request,"hod_template/add_subject_template.html",{"staffs":staffs, "courses":courses})

@roles_required(ADMINISTRATOR)
@login_required
def manage_course(request):
    courses = Courses.objects.all()
    return render(request,"hod_template/manage_course_template.html",{ "courses":courses})

@roles_required(ADMINISTRATOR)
@login_required
def get_subjects_list(request):
    departments = Courses.objects.all()
    return render(request,"hod_template/get_subjects_template.html",{"departments":departments})

@roles_required(ADMINISTRATOR)
@login_required
def manage_subject(request):
    department = request.POST.get('department')
    semester = request.POST.get('semester')
    subjects = Subjects.objects.filter(course_id__course_name=department, sem=semester)
    return render(request, "hod_template/manage_subject_template.html", {"subjects": subjects})

@roles_required(ADMINISTRATOR)
@login_required 
@csrf_protect
@api_view(['POST'])
def add_course_form_api(request):
    serializer = CourseSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    else:
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@roles_required(ADMINISTRATOR)
@login_required   
def add_subject_form_save(request):
    if request.method != "POST":
        return HttpResponse("METHOD NOT ALLOWED")
    else:
        subject_name = request.POST.get("subject_name")
        course_id = request.POST.get("course")
        staff_id = request.POST.get("staff_id")
        subject_code = request.POST.get("subject_code")
        sem = request.POST.get("sem")
        try:
            with transaction.atomic():
                course = get_object_or_404(Courses, id=course_id)
                staff = get_object_or_404(CustomUser, id=staff_id)
                subject = Subjects.objects.create(
                    subject_code=subject_code,
                    subject_name=subject_name,
                    course_id=course,
                    staff_id=staff,
                    sem = sem,
                )
                messages.success(request, "ADDED SUBJECT DETAILS!")
                return HttpResponseRedirect("/add_subject")
        except Exception as e:
            with transaction.atomic():
                transaction.set_rollback(True)
                messages.error(request, "FAILED TO ADD SUBJECT DETAILS - " + str(e))
            return HttpResponseRedirect("/add_subject")

@roles_required(ADMINISTRATOR)
@login_required
def edit_subject(request,subject_id):
    subject=get_object_or_404(Subjects, id=subject_id)
    courses=Courses.objects.all()
    staffs=CustomUser.objects.filter(user_type=2)
    return render(request,"hod_template/edit_subject_template.html",{"subject":subject,"staffs":staffs,"courses":courses})

@roles_required(ADMINISTRATOR)
@login_required
def edit_course(request,course_id):
    course=get_object_or_404(Courses, id=course_id)
    return render(request,"hod_template/edit_course_template.html",{"course":course})

@roles_required(ADMINISTRATOR)
@login_required
def edit_session(request, session_year_id):
    session_year = SessionYearModel.objects.get(id=session_year_id)
    if request.method == 'POST':
        session_start_year = request.POST.get('session_start_year')
        session_end_year = request.POST.get('session_end_year')
        try:
            #updating to new values
            session_year.session_start_year = session_start_year
            session_year.session_end_year = session_end_year
            session_year.save()

            messages.success(request, 'SESSION YEAR UPDATED!')
            return HttpResponseRedirect("/edit_session/"+ str(session_year_id))
        except Exception as e:
            messages.error(request, 'SESSION YEAR UPDATE FAILED - '+ str(e))
    return render(request, 'hod_template/edit_session_template.html', {'session_year': session_year})

@roles_required(ADMINISTRATOR)
@csrf_protect
@api_view(['PUT', 'POST'])
def update_course(request, course_id):
    try:
        course = get_object_or_404(Courses, id=course_id)
    except Courses.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    serializer = CourseSerializer(course, data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@roles_required(ADMINISTRATOR)
@login_required
def add_session(request):
    return render(request,"hod_template/add_session_template.html")

@roles_required(ADMINISTRATOR)
@login_required
def manage_session(request):
    session = SessionYearModel.objects.all()
    return render(request,"hod_template/manage_session_template.html",{"sessionyearmodel":session})

@roles_required(ADMINISTRATOR)
@csrf_protect
@api_view(['POST'])
def add_session_form_api(request):
    serializer = SessionYearSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    else:
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@roles_required(ADMINISTRATOR)
@login_required   
def edit_subject_form(request):
    if request.method != 'POST':
        return HttpResponse("<h2>METHOD NOT PERMITTED</h2>")
    else:
        subject_id = request.POST.get('subject_id')
        subject_name = request.POST.get("subject_name")
        staff_id = request.POST.get("staff")
        course_id = request.POST.get("course")
        try:
            subject=get_object_or_404(Subjects, id=subject_id)
            subject.subject_name= subject_name
            staff=CustomUser.objects.get(id=staff_id)
            subject.staff_id = staff
            course = get_object_or_404(Courses, id=course_id)
            subject.course_id = course
            subject.save() 
            
            messages.success(request,"SUCCESSFULY UPDATED THE DETAILS")
            return HttpResponseRedirect("/edit_subject/"+subject_id)
        except Exception as e:
            messages.error(request,"FAILED TO UPDATE THE DETAILS "+str(e))
            return HttpResponseRedirect("/edit_subject/"+subject_id) 

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
@csrf_protect
def delete_course(request):
    course_id = request.POST.get('course_id')
    try:
        course = get_object_or_404(Courses, id=course_id)
    
        course.delete()
        messages.success(request,"SUCCESSFULY DELETED THE DETAILS")
        return HttpResponseRedirect("/manage_course")
    except Courses.DoesNotExist:
        return JsonResponse({'error': f'Course object with id {course_id} does not exist'}, status=404)
    except Exception as e:
        messages.error(request,"FAILED TO DELETE THE DETAILS " +str(e))
        return HttpResponseRedirect("/manage_course")

@roles_required(ADMINISTRATOR)
@login_required
def delete_course_confirm(request,course_id):
    course=get_object_or_404(Courses, id=course_id)
    return render(request,"hod_template/delete_course_template.html",{"course":course})

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
@csrf_protect
def delete_subject(request):
    subject_id = request.POST.get('subject_id')
    try:
        # Get the subject
        subject = get_object_or_404(Subjects, id=subject_id)
        
        # Delete the subject
        subject.delete()

        messages.success(request,"SUCCESSFULY DELETED THE DETAILS")
        return HttpResponseRedirect("/get_subjects_list")
    except Exception as e:
            messages.error(request,"Subject does not exist "+str(e))
            return HttpResponseRedirect("/get_subjects_list")


    '''return JsonResponse({'message': 'Subject deleted successfully.'})
    except Subjects.DoesNotExist:
        return JsonResponse({'message': 'Subject does not exist.'}, status=404)
    except Exception as e:
        return JsonResponse({'message': str(e)}, status=500)'''

@roles_required(ADMINISTRATOR)
@login_required
def delete_subject_confirm(request,subject_id):
    subject = get_object_or_404(Subjects, id=subject_id)
    return render(request,"hod_template/delete_subject_template.html",{"subject":subject})

@roles_required(ADMINISTRATOR)
@login_required
@require_POST
@csrf_protect
def delete_session(request):
    session_id = request.POST.get('session_id')
    try:
        # Get the session
        session = get_object_or_404(SessionYearModel, id=session_id)

        # Delete the session
        session.delete()

        messages.success(request,"SUCCESSFULY DELETED THE DETAILS")
        return HttpResponseRedirect("/manage_session")
    except Exception as e:
            messages.error(request,"Session does not exist "+str(e))
            return HttpResponseRedirect("/manage_session")

@roles_required(ADMINISTRATOR)
@login_required
def delete_session_confirm(request,session_id):
    session = get_object_or_404(SessionYearModel, id=session_id)
    return render(request,"hod_template/delete_session_template.html",{"session":session})
