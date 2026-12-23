from django import forms

from . import models as m


def make(model, **widgets):
    meta = type('Meta', (), {'model': model, 'fields': '__all__', 'widgets': widgets})
    return type(model.__name__ + 'Form', (forms.ModelForm,), {'Meta': meta})


day = forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')
clock = forms.TimeInput(attrs={'type': 'time'}, format='%H:%M')

CourseForm = make(m.Course)
TeacherForm = make(m.Teacher)
StudentForm = make(m.Student)
SubjectForm = make(m.Subject)
FeeForm = make(m.Fee, due_date=day, paid_on=day)
NoticeForm = make(m.Notice, date=day)


class SlotForm(make(m.Slot, start=clock, end=clock)):
    def clean(self):
        data = super().clean()
        if data.get('start') and data.get('end') and data['end'] <= data['start']:
            self.add_error('end', 'End time must be after the start time.')
        return data
