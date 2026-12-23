from .views import role


def who(request):
    return {'role': role(request.user) if request.user.is_authenticated else ''}
