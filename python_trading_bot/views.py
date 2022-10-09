from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def alert(request):
    data = {
        'message': 'Hello World!',
        'status': 'OK'
    }

    print(request.body)
    if (request.method == "POST"):
        return JsonResponse(data) 

    if (request.method == "GET"):
        return JsonResponse(data)