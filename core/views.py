from django.http import HttpResponse


def home(request):
    return HttpResponse("Django app is set up and running.")
