from django.db import transaction
"""Department, subject and academic-year workflows, including legacy JSON adapters."""
import json
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST, require_http_methods
from ..models import Courses, Subjects, SessionYearModel
from ..forms import DepartmentForm, SubjectForm, AcademicYearForm
from ..permissions import roles_required, ADMINISTRATOR

def _data(request):
    values = request.POST.dict()
    if request.content_type == 'application/json':
        try: values = json.loads(request.body)
        except (ValueError, UnicodeDecodeError): return {}
    for old,new in {'course':'course_id','staff':'staff_id'}.items():
        if old in values: values[new] = values[old]
    return values

def _form_page(request, form_type, title, destination, instance=None):
    form = form_type(_data(request) if request.method=='POST' else None, instance=instance)
    for field in form.fields.values(): field.widget.attrs['class']='form-control'
    if request.method=='POST' and form.is_valid():
        form.save()
        messages.success(request,'Details saved successfully.')
        return redirect(destination)
    return render(request,'portal/shared/model_form.html',{'form':form,'form_title':title})

@roles_required(ADMINISTRATOR)
def add_course(request): return _form_page(request,DepartmentForm,'Add department','manage_course')
@roles_required(ADMINISTRATOR)
def edit_course(request,course_id): return _form_page(request,DepartmentForm,'Edit department','manage_course',get_object_or_404(Courses,pk=course_id))
@roles_required(ADMINISTRATOR)
def add_subject(request): return _form_page(request,SubjectForm,'Add subject','get_subjects_list')
@roles_required(ADMINISTRATOR)
def edit_subject(request,subject_id): return _form_page(request,SubjectForm,'Edit subject','get_subjects_list',get_object_or_404(Subjects,pk=subject_id))
@roles_required(ADMINISTRATOR)
@require_POST
def add_subject_form_save(request): return add_subject(request)
@roles_required(ADMINISTRATOR)
@require_POST
def edit_subject_form(request): return edit_subject(request,request.POST.get('subject_id'))
@roles_required(ADMINISTRATOR)
def add_session(request): return _form_page(request,AcademicYearForm,'Add academic year','manage_session')
@roles_required(ADMINISTRATOR)
def edit_session(request,session_year_id): return _form_page(request,AcademicYearForm,'Edit academic year','manage_session',get_object_or_404(SessionYearModel,pk=session_year_id))

@roles_required(ADMINISTRATOR)
def manage_course(request): return render(request,'portal/academics/department_list.html',{'courses':Courses.objects.all()})
@roles_required(ADMINISTRATOR)
def manage_session(request): return render(request,'portal/academics/academic_year_list.html',{'sessionyearmodel':SessionYearModel.objects.all()})
@roles_required(ADMINISTRATOR)
def get_subjects_list(request): return manage_subject(request)
@roles_required(ADMINISTRATOR)
def manage_subject(request):
    values=request.POST if request.method=='POST' else request.GET
    subjects=Subjects.objects.select_related('course_id','staff_id').all()
    if values.get('department'): subjects=subjects.filter(course_id__course_name=values['department'])
    if values.get('semester'): subjects=subjects.filter(sem=values['semester'])
    return render(request,'portal/academics/subject_list.html',{'subjects':subjects,'departments':Courses.objects.all(),'show_semester':True,'filters':values})

def _json_save(request,form_type,instance=None):
    form=form_type(_data(request),instance=instance)
    if not form.is_valid(): return JsonResponse(form.errors,status=400)
    saved=form.save()
    values={name:form.cleaned_data[name] for name in form.fields}
    values['id']=saved.pk
    return JsonResponse(values,status=200 if instance else 201)

@roles_required(ADMINISTRATOR)
@csrf_protect
@require_POST
def add_course_form_api(request): return _json_save(request,DepartmentForm)
@roles_required(ADMINISTRATOR)
@csrf_protect
@require_http_methods(['POST','PUT'])
def update_course(request,course_id): return _json_save(request,DepartmentForm,get_object_or_404(Courses,pk=course_id))
@roles_required(ADMINISTRATOR)
@csrf_protect
@require_POST
def add_session_form_api(request): return _json_save(request,AcademicYearForm)

def _delete(request,model,key,destination):
    record=get_object_or_404(model,pk=request.POST.get(key))
    try:
        record.delete()
        messages.success(request,'Record deleted.')
    except Exception:
        messages.error(request,'This record is still used by other records and could not be deleted.')
    return redirect(destination)

@roles_required(ADMINISTRATOR)
@require_POST
def delete_course(request): return _delete(request,Courses,'course_id','manage_course')
@roles_required(ADMINISTRATOR)
@require_POST
def delete_subject(request): return _delete(request,Subjects,'subject_id','get_subjects_list')
@roles_required(ADMINISTRATOR)
@require_POST
def delete_session(request): return _delete(request,SessionYearModel,'session_id','manage_session')
@roles_required(ADMINISTRATOR)
def delete_course_confirm(request,course_id):
    record=get_object_or_404(Courses,pk=course_id)
    if request.method=='POST':
        account=getattr(record,'admin',None)
        if account and account.pk==request.user.pk:
            messages.error(request,'You cannot delete your own account.')
        else:
            try:
                with transaction.atomic():
                    (account or record).delete()
                messages.success(request,'Record deleted.')
            except Exception:
                messages.error(request,'This record is still referenced and could not be deleted.')
        return redirect('portal:departments')
    return render(request,'portal/shared/delete_confirm.html',{'record_label':'Department','record_name':str(getattr(record,'admin',record))})

@roles_required(ADMINISTRATOR)
def delete_subject_confirm(request,subject_id):
    record=get_object_or_404(Subjects,pk=subject_id)
    if request.method=='POST':
        account=getattr(record,'admin',None)
        if account and account.pk==request.user.pk:
            messages.error(request,'You cannot delete your own account.')
        else:
            try:
                with transaction.atomic():
                    (account or record).delete()
                messages.success(request,'Record deleted.')
            except Exception:
                messages.error(request,'This record is still referenced and could not be deleted.')
        return redirect('portal:subjects')
    return render(request,'portal/shared/delete_confirm.html',{'record_label':'Subject','record_name':str(getattr(record,'admin',record))})

@roles_required(ADMINISTRATOR)
def delete_session_confirm(request,session_id):
    record=get_object_or_404(SessionYearModel,pk=session_id)
    if request.method=='POST':
        account=getattr(record,'admin',None)
        if account and account.pk==request.user.pk:
            messages.error(request,'You cannot delete your own account.')
        else:
            try:
                with transaction.atomic():
                    (account or record).delete()
                messages.success(request,'Record deleted.')
            except Exception:
                messages.error(request,'This record is still referenced and could not be deleted.')
        return redirect('portal:academic_years')
    return render(request,'portal/shared/delete_confirm.html',{'record_label':'Academic year','record_name':str(getattr(record,'admin',record))})

