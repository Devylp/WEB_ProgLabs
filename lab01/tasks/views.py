from django.http import JsonResponse
from django.views.decorators.http import require_safe


@require_safe
def home(request):
    return JsonResponse({"service": "Task API", "method": request.method, "path": request.path})
