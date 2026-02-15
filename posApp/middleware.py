# posApp/middleware.py
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required
from django.utils.deprecation import MiddlewareMixin

class LoginRedirectMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        # Check if user is authenticated but trying to access login page
        if request.user.is_authenticated and request.path == '/login/':
            return redirect('home-page')
        return response