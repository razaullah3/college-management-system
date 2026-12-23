"""Creates demo logins and made-up data. No real student information."""
import random
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.crypto import get_random_string

from college.models import Attendance, Course, Fee, Notice, Result, Slot, Student, Subject, Teacher


class Command(BaseCommand):
    help = 'Fill the database with demo logins and made-up records.'

    def handle(self, *args, **options):
        if Course.objects.exists():
            self.stdout.write('Data already present, nothing changed.')
            return
        rnd = random.Random(11)
        today = timezone.localdate()
        logins = []

        def login(username, staff=False):
            password = get_random_string(8, 'abcdefghjkmnpqrstuvwxyz23456789')
            logins.append(f'{username}  {password}')
            return User.objects.create_user(username, password=password, is_staff=staff, is_superuser=staff)

        login('admin', staff=True)
        courses = [Course.objects.create(name=n, code=c, semester_fee=f) for n, c, f in
                   [('BS Computer Science', 'BSCS', 35000), ('BS Business Administration', 'BBA', 32000), ('BS English', 'BSEN', 25000)]]
        teachers = [Teacher.objects.create(name=n, qualification=q, user=login(u)) for n, q, u in
                    [('Demo Teacher One', 'MS Computer Science', 'teacher'), ('Demo Teacher Two', 'MBA', 'teacher2'), ('Demo Teacher Three', 'MA English', 'teacher3')]]
        names = {'BSCS': ['Programming', 'Databases', 'Web Engineering'], 'BBA': ['Accounting', 'Marketing', 'Management'], 'BSEN': ['Linguistics', 'Literature', 'Writing']}
        times = [('09:00', '10:00'), ('10:00', '11:00'), ('11:30', '12:30')]
        for c, t in zip(courses, teachers):
            for i, name in enumerate(names[c.code]):
                sub = Subject.objects.create(name=name, course=c, semester=1, teacher=t)
                for day in (1 + i, 4 + i):
                    Slot.objects.create(subject=sub, day=day, start=times[i][0], end=times[i][1], room=f'R-{courses.index(c) + 1}0{i + 1}')
            for n in range(1, 9):
                roll = f'{c.code}-{n:03d}'
                s = Student.objects.create(roll_no=roll, name=f'Demo Student {c.code} {n}', course=c, semester=1,
                                           user=login(roll.lower()) if roll == 'BSCS-001' else None)
                Fee.objects.create(student=s, title='Semester 1 fee', amount=c.semester_fee, paid_on=None if n % 3 == 0 else today)
                for sub in Subject.objects.filter(course=c):
                    Attendance.objects.bulk_create(Attendance(student=s, subject=sub, date=today - timedelta(days=d), present=rnd.random() > .15) for d in range(1, 11))
                    Result.objects.create(student=s, subject=sub, exam='mid', marks=rnd.randint(45, 95))
        Notice.objects.create(title='Mid term results are out', body='Students can open their result card from the menu.')
        Notice.objects.create(title='Fee submission', body='Please clear pending semester fees before the final term.')
        (settings.BASE_DIR / 'demo_login.txt').write_text('\n'.join(logins) + '\n')
        self.stdout.write('Demo data created. Logins are in demo_login.txt')
