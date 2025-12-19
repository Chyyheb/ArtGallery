# core/context_processors.py
def user_context(request):
    user_id = request.session.get('user_id')
    if user_id:
        try:
            from .models import User
            user = User.objects.get(idUser=user_id)
            return {'user': user}
        except User.DoesNotExist:
            return {'user': None}
    return {'user': None}