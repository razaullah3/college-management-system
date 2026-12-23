import csv
from datetime import date
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, F, ProtectedError, Q, Sum
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.views.decorators.http import require_POST

from . import forms
from .models import Attendance, Course, Fee, Notice, Result, Slot, Student, Subject, Teacher

# one generic list / add / edit / delete for every admin section
SECTIONS = {
    'students': (Student, forms.StudentForm, 'Students', ['roll_no', 'name', 'course', 'semester', 'phone'], ['roll_no', 'name']),
    'teachers': (Teacher, forms.TeacherForm, 'Teachers', ['name', 'qualification', 'phone'], ['name']),
    'courses': (Course, forms.CourseForm, 'Courses', ['code', 'name', 'semester_fee'], ['name', 'code']),
    'subjects': (Subject, forms.SubjectForm, 'Subjects', ['name', 'course', 'semester', 'teacher'], ['name']),
    'timetable-slots': (Slot, forms.SlotForm, 'Class slots', ['subject', 'day', 'start', 'end', 'room'], ['subject__name', 'room']),
    'fees': (Fee, forms.FeeForm, 'Fees', ['student', 'title', 'amount', 'due_date', 'paid_on'], ['student__name', 'student__roll_no', 'title']),
    'notices': (Notice, forms.NoticeForm, 'Notices', ['date', 'title'], ['title']),
}


def role(user):
    if user.is_staff:
        return 'admin'
    if hasattr(user, 'teacher'):
        return 'teacher'
    return 'student' if hasattr(user, 'student') else 'none'


def allow(*roles):
    def deco(view):
        @wraps(view)
        @login_required
        def inner(request, *args, **kwargs):
            if role(request.user) not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return inner
    return deco


def section(name):
    if name not in SECTIONS:
        raise Http404
    return SECTIONS[name]


def new_login(obj, username):
    """Creates the login for a new teacher or student and returns the one-time password."""
    base, n = username, 1
    while User.objects.filter(username=username).exists():
        n += 1
        username = f'{base}{n}'
    password = get_random_string(8, 'abcdefghjkmnpqrstuvwxyz23456789')
    obj.user = User.objects.create_user(username, password=password)
    obj.save(update_fields=['user'])
    return username, password


@allow('admin')
def item_list(request, name):
    model, _, title, cols, search = section(name)
    qs = model.objects.all()
    q = request.GET.get('q', '').strip()
    if q:
        cond = Q()
        for f in search:
            cond |= Q(**{f + '__icontains': q})
        qs = qs.filter(cond)
    page = Paginator(qs, 15).get_page(request.GET.get('page'))
    rows = []
    for obj in page:
        cells = []
        for c in cols:
            show = getattr(obj, f'get_{c}_display', None)
            value = show() if show else getattr(obj, c)
            cells.append('—' if value in (None, '') else value)
        rows.append((obj, cells))
    heads = [model._meta.get_field(c).verbose_name.capitalize() for c in cols]
    return render(request, 'college/list.html', {'name': name, 'title': title, 'heads': heads, 'rows': rows, 'page': page, 'q': q})


@allow('admin')
def item_edit(request, name, pk=None):
    model, form_class, title, _, _ = section(name)
    obj = get_object_or_404(model, pk=pk) if pk else None
    form = form_class(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        if model in (Student, Teacher) and saved.user is None:
            username = saved.roll_no.lower() if model is Student else saved.name.split()[-1].lower()
            username, password = new_login(saved, username)
            messages.info(request, f'Login created. Username: {username}  Password: {password}  (shown only once, note it down)')
        messages.success(request, 'Saved.')
        return redirect('list', name)
    return render(request, 'college/form.html', {'form': form, 'title': ('Edit: ' if obj else 'Add: ') + title, 'name': name, 'obj': obj})


@allow('admin')
@require_POST
def item_delete(request, name, pk):
    obj = get_object_or_404(section(name)[0], pk=pk)
    user = getattr(obj, 'user', None)
    try:
        obj.delete()
    except ProtectedError:
        messages.error(request, 'Cannot delete: other records use it. Remove those first.')
    else:
        if user:
            user.delete()
        messages.success(request, 'Deleted.')
    return redirect('list', name)


@allow('admin')
@require_POST
def reset_password(request, name, pk):
    obj = get_object_or_404(section(name)[0], pk=pk)
    if name not in ('students', 'teachers') or obj.user is None:
        raise Http404
    password = get_random_string(8, 'abcdefghjkmnpqrstuvwxyz23456789')
    obj.user.set_password(password)
    obj.user.save()
    messages.info(request, f'New password for {obj.user.username}: {password}')
    return redirect('list', name)


def percent(qs):
    total = qs.count()
    return round(qs.filter(present=True).count() * 100 / total) if total else None


@login_required
def dashboard(request):
    ctx = {'notices': Notice.objects.all()[:4]}
    who = role(request.user)
    if who == 'admin':
        paid = Fee.objects.filter(paid_on__isnull=False).aggregate(s=Sum('amount'))['s'] or 0
        due = Fee.objects.filter(paid_on__isnull=True).aggregate(s=Sum('amount'))['s'] or 0
        ctx['cards'] = [('Students', Student.objects.count()), ('Teachers', Teacher.objects.count()), ('Courses', Course.objects.count()),
                        ('Fees collected', f'Rs {paid:,.0f}'), ('Fees pending', f'Rs {due:,.0f}')]
        ctx['bars'] = [(c.code, percent(Attendance.objects.filter(subject__course=c)) or 0) for c in Course.objects.all()]
        ctx['bar_title'] = 'Attendance by course'
    elif who == 'teacher':
        mine = Subject.objects.filter(teacher=request.user.teacher).select_related('course')
        ctx['subjects'] = mine
        ctx['cards'] = [('My subjects', mine.count()), ('My students', len({s.pk for sub in mine for s in sub.students()}))]
    elif who == 'student':
        s = request.user.student
        due = Fee.objects.filter(student=s, paid_on__isnull=True).aggregate(x=Sum('amount'))['x'] or 0
        overall = percent(Attendance.objects.filter(student=s))
        ctx['cards'] = [('Course', s.course.code), ('Semester', s.semester), ('Attendance', f'{overall}%' if overall is not None else '—'), ('Fee due', f'Rs {due:,.0f}')]
        ctx['bars'] = [(sub.name, percent(Attendance.objects.filter(student=s, subject=sub)) or 0)
                       for sub in Subject.objects.filter(course=s.course, semester=s.semester)]
        ctx['bar_title'] = 'My attendance'
    return render(request, 'college/dashboard.html', ctx)


def my_subject(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    if not request.user.is_staff and subject.teacher_id != request.user.teacher.pk:
        raise PermissionDenied
    return subject


@allow('admin', 'teacher')
def classes(request):
    subjects = Subject.objects.select_related('course', 'teacher').annotate(n=Count('course__student', filter=Q(course__student__semester=F('semester'))))
    if role(request.user) == 'teacher':
        subjects = subjects.filter(teacher=request.user.teacher)
    return render(request, 'college/classes.html', {'subjects': subjects})


@allow('admin', 'teacher')
def attendance(request, pk):
    subject = my_subject(request, pk)
    try:
        day = date.fromisoformat(request.POST.get('date') or request.GET.get('date') or '')
    except ValueError:
        day = timezone.localdate()
    students = list(subject.students())
    if request.method == 'POST':
        if day > timezone.localdate():
            messages.error(request, 'Attendance cannot be marked for a future date.')
        else:
            here = set(request.POST.getlist('present'))
            for s in students:
                Attendance.objects.update_or_create(student=s, subject=subject, date=day, defaults={'present': str(s.pk) in here})
            messages.success(request, f'Attendance saved for {day:%d %b %Y}.')
        return redirect(f'{request.path}?date={day}')
    saved = dict(Attendance.objects.filter(subject=subject, date=day).values_list('student_id', 'present'))
    rows = [(s, saved.get(s.pk, True)) for s in students]
    return render(request, 'college/attendance.html', {'subject': subject, 'day': day.isoformat(), 'rows': rows})


@allow('admin', 'teacher')
def marks(request, pk):
    subject = my_subject(request, pk)
    exam = request.POST.get('exam') or request.GET.get('exam') or 'mid'
    if exam not in dict(Result.EXAMS):
        raise Http404
    students = list(subject.students())
    if request.method == 'POST':
        wrong = 0
        for s in students:
            value = request.POST.get(f'm{s.pk}', '').strip()
            if value == '':
                continue
            if value.isdecimal() and int(value) <= 100:
                Result.objects.update_or_create(student=s, subject=subject, exam=exam, defaults={'marks': int(value)})
            else:
                wrong += 1
        if wrong:
            messages.error(request, f'{wrong} value(s) not saved: marks must be 0 to 100.')
        messages.success(request, 'Marks saved.')
        return redirect(f'{request.path}?exam={exam}')
    saved = dict(Result.objects.filter(subject=subject, exam=exam).values_list('student_id', 'marks'))
    rows = [(s, saved.get(s.pk, '')) for s in students]
    return render(request, 'college/marks.html', {'subject': subject, 'exam': exam, 'exams': Result.EXAMS, 'rows': rows})


@login_required
def result_card(request, pk=None):
    if role(request.user) == 'student':
        student = request.user.student          # students only ever see their own card
    elif request.user.is_staff and pk:
        student = get_object_or_404(Student, pk=pk)
    else:
        raise PermissionDenied
    results = Result.objects.filter(student=student).select_related('subject').order_by('exam', 'subject__name')
    average = round(sum(r.marks for r in results) / len(results)) if results else None
    return render(request, 'college/result.html', {'student': student, 'results': results, 'average': average,
                                                   'attendance': percent(Attendance.objects.filter(student=student))})


@allow('student')
def my_fees(request):
    return render(request, 'college/my_fees.html', {'fees': Fee.objects.filter(student=request.user.student)})


@login_required
def timetable(request):
    slots = Slot.objects.select_related('subject__course', 'subject__teacher')
    who = role(request.user)
    if who == 'student':
        s = request.user.student
        slots = slots.filter(subject__course=s.course, subject__semester=s.semester)
    elif who == 'teacher':
        slots = slots.filter(subject__teacher=request.user.teacher)
    days = [(label, [x for x in slots if x.day == n]) for n, label in Slot.DAYS]
    return render(request, 'college/timetable.html', {'days': days})


@allow('admin')
@require_POST
def pay_fee(request, pk):
    Fee.objects.filter(pk=pk, paid_on__isnull=True).update(paid_on=timezone.localdate())
    messages.success(request, 'Fee marked as paid.')
    return redirect('list', 'fees')


@allow('admin')
def export_students(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="students.csv"'
    out = csv.writer(response)
    out.writerow(['Roll number', 'Name', 'Course', 'Semester', 'Phone', 'Email'])
    safe = lambda v: "'" + v if str(v).startswith(('=', '+', '-', '@')) else v   # stops Excel running it as a formula
    for s in Student.objects.select_related('course'):
        out.writerow([safe(v) for v in [s.roll_no, s.name, s.course.code, s.semester, s.phone, s.email]])
    return response
