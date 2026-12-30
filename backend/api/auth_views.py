import json
from django.conf import settings
from django.db.models import Max
from zoneinfo import ZoneInfo
from .models import Order

from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.cache import never_cache

from .permissions import role_for


def user_data(user):
    role = role_for(user)
    if role == "demo":
        latest = Order.objects.aggregate(latest=Max("created_at"))["latest"]
        return {"id": 0, "username": "Demo visitor", "role": "demo",
                "demo_end": latest.astimezone(ZoneInfo("Asia/Kolkata")).date().isoformat() if latest else None}
    if role is None:
        return None
    return {"id": user.pk, "username": user.get_username(), "role": role}


@never_cache
@ensure_csrf_cookie
@require_GET
def session_view(request):
    return JsonResponse({"user": user_data(request.user)})


@never_cache
@csrf_protect
@require_POST
def login_view(request):
    if settings.PUBLIC_DEMO:
        return JsonResponse({"detail": "This public demo is read-only and needs no account."}, status=403)
    try:
        payload = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"detail": "Invalid request."}, status=400)
    if not isinstance(payload, dict):
        return JsonResponse({"detail": "Invalid request."}, status=400)
    username, password = payload.get("username"), payload.get("password")
    if not isinstance(username, str) or not isinstance(password, str) or len(username) > 150 or len(password) > 1024:
        return JsonResponse({"detail": "Invalid credentials."}, status=400)
    user = authenticate(request, username=username, password=password)
    if user is None or role_for(user) is None:
        return JsonResponse({"detail": "Invalid username or password."}, status=403)
    login(request, user)
    return JsonResponse({"user": user_data(user)})


@never_cache
@csrf_protect
@require_POST
def logout_view(request):
    logout(request)
    return JsonResponse({"user": None})

