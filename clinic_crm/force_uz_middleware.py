from django.utils import translation


class ForceUzbekMiddleware:
    """Force Uzbek language for every request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        translation.activate("uz")
        request.LANGUAGE_CODE = "uz"
        response = self.get_response(request)
        translation.deactivate()
        return response
