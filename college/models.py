from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

SEMESTERS = [(i, f'Semester {i}') for i in range(1, 9)]


class Course(models.Model):
    name = models.CharField(max_length=80, unique=True)
    code = models.CharField(max_length=10, unique=True)
    semester_fee = models.DecimalField(max_digits=9, decimal_places=2, default=0, validators=[MinValueValidator(Decimal('0'))])

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.code} - {self.name}'


class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, editable=False)
    name = models.CharField(max_length=80)
    phone = models.CharField(max_length=20, blank=True)
    qualification = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, editable=False)
    roll_no = models.CharField('Roll number', max_length=20, unique=True)
    name = models.CharField(max_length=80)
    course = models.ForeignKey(Course, on_delete=models.PROTECT)
    semester = models.PositiveSmallIntegerField(choices=SEMESTERS, default=1)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)

    class Meta:
        ordering = ['roll_no']

    def __str__(self):
        return f'{self.roll_no} - {self.name}'


class Subject(models.Model):
    name = models.CharField(max_length=80)
    course = models.ForeignKey(Course, on_delete=models.PROTECT)
    semester = models.PositiveSmallIntegerField(choices=SEMESTERS, default=1)
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['course', 'semester', 'name']
        unique_together = ['name', 'course', 'semester']

    def __str__(self):
        return f'{self.name} ({self.course.code} {self.semester})'

    def students(self):
        return Student.objects.filter(course=self.course, semester=self.semester)


class Slot(models.Model):
    DAYS = [(i, d) for i, d in enumerate(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], 1)]
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    day = models.PositiveSmallIntegerField(choices=DAYS)
    start = models.TimeField()
    end = models.TimeField()
    room = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ['day', 'start']


class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    date = models.DateField()
    present = models.BooleanField(default=True)

    class Meta:
        unique_together = ['student', 'subject', 'date']


class Result(models.Model):
    EXAMS = [('mid', 'Mid term'), ('final', 'Final term')]
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    exam = models.CharField(max_length=5, choices=EXAMS)
    marks = models.PositiveSmallIntegerField(validators=[MaxValueValidator(100)])

    class Meta:
        unique_together = ['student', 'subject', 'exam']

    @property
    def grade(self):
        return next(g for low, g in [(85, 'A'), (70, 'B'), (60, 'C'), (50, 'D'), (0, 'F')] if self.marks >= low)


class Fee(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    title = models.CharField(max_length=60)
    amount = models.DecimalField(max_digits=9, decimal_places=2, validators=[MinValueValidator(Decimal('0'))])
    due_date = models.DateField(default=timezone.localdate)
    paid_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-due_date', 'student__roll_no']


class Notice(models.Model):
    title = models.CharField(max_length=120)
    body = models.TextField()
    date = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ['-date', '-id']
