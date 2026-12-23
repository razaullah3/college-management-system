from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string

from .models import Attendance, Course, Fee, Result, Student, Subject, Teacher


def person(username, **extra):
    return User.objects.create_user(username, password=get_random_string(16), **extra)


class CollegeTests(TestCase):
    def setUp(self):
        self.admin = person('boss', is_staff=True)
        self.course = Course.objects.create(name='Computer Science', code='CS', semester_fee=100)
        self.teacher = Teacher.objects.create(name='T One', user=person('t1'))
        self.other = Teacher.objects.create(name='T Two', user=person('t2'))
        self.student = Student.objects.create(roll_no='CS-1', name='S One', course=self.course, user=person('s1'))
        self.mate = Student.objects.create(roll_no='CS-2', name='S Two', course=self.course)
        self.subject = Subject.objects.create(name='Databases', course=self.course, teacher=self.teacher)

    def as_(self, user):
        self.client.force_login(user)

    def test_login_required(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get(response.url).status_code, 200)

    def test_admin_pages_open(self):
        self.as_(self.admin)
        for name in ['students', 'teachers', 'courses', 'subjects', 'timetable-slots', 'fees', 'notices']:
            self.assertEqual(self.client.get(reverse('list', args=[name])).status_code, 200, name)
            self.assertEqual(self.client.get(reverse('add', args=[name])).status_code, 200, name)
        for url in ['/', '/classes/', '/timetable/', f'/result/{self.student.pk}/', f'/manage/students/{self.student.pk}/',
                    f'/classes/{self.subject.pk}/attendance/', f'/classes/{self.subject.pk}/marks/', '/export/students.csv']:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_new_student_gets_a_login(self):
        self.as_(self.admin)
        self.client.post(reverse('add', args=['students']), {'roll_no': 'CS-9', 'name': 'New', 'course': self.course.pk, 'semester': 1})
        self.assertEqual(Student.objects.get(roll_no='CS-9').user.username, 'cs-9')

    def test_teacher_marks_attendance_and_marks(self):
        self.as_(self.teacher.user)
        today = timezone.localdate().isoformat()
        self.client.post(reverse('attendance', args=[self.subject.pk]), {'date': today, 'present': [self.student.pk]})
        self.assertEqual(list(Attendance.objects.order_by('student__roll_no').values_list('present', flat=True)), [True, False])
        self.client.post(reverse('marks', args=[self.subject.pk]), {'exam': 'mid', f'm{self.student.pk}': '88', f'm{self.mate.pk}': '150'})
        self.assertEqual(Result.objects.count(), 1)
        self.assertEqual(Result.objects.get().grade, 'A')

    def test_other_teacher_and_student_are_blocked(self):
        self.as_(self.other.user)
        self.assertEqual(self.client.get(reverse('attendance', args=[self.subject.pk])).status_code, 403)
        self.as_(self.student.user)
        for url in ['/manage/students/', '/classes/', f'/classes/{self.subject.pk}/marks/', f'/result/{self.mate.pk}/' ]:
            response = self.client.get(url)
            if url.startswith('/result/'):
                self.assertContains(response, 'S One')      # always their own card
                self.assertNotContains(response, 'S Two')
            else:
                self.assertEqual(response.status_code, 403, url)
        for url in ['/', '/result/', '/my-fees/', '/timetable/']:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_teacher_counts_only_own_semester_and_bad_marks_are_safe(self):
        Student.objects.create(roll_no='CS-3', name='Senior', course=self.course, semester=3)
        self.as_(self.teacher.user)
        self.assertIn(('My students', 2), self.client.get('/').context['cards'])
        response = self.client.post(reverse('marks', args=[self.subject.pk]), {'exam': 'mid', f'm{self.student.pk}': '\u00b2'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Result.objects.count(), 0)

    def test_fee_paid_and_used_course_not_deleted(self):
        self.as_(self.admin)
        fee = Fee.objects.create(student=self.student, title='Fee', amount=100)
        self.client.post(reverse('pay_fee', args=[fee.pk]))
        fee.refresh_from_db()
        self.assertEqual(fee.paid_on, timezone.localdate())
        self.client.post(reverse('delete', args=['courses', self.course.pk]))
        self.assertTrue(Course.objects.filter(pk=self.course.pk).exists())
