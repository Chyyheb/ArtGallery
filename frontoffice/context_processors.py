# frontoffice/context_processors.py
from core.models import User

def user_context(request):
    user_id = request.session.get('user_id')
    context = {
        'user_session': None,
        'user_role': None
    }

    if user_id:
        try:
            user = User.objects.get(idUser=user_id)
            context['user_session'] = user
            context['user_role'] = user.role
        except User.DoesNotExist:
            pass

    return context
