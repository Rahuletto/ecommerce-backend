from django.http import HttpResponse


def home(request):
    """Simple landing view to verify the app is running."""
    return HttpResponse("Django app is set up and running.")
