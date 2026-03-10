"""
API Gateway Middleware:
1. LoggingMiddleware — logs all requests with timing
2. RateLimitMiddleware — simple in-memory rate limiting (100 req/min per IP)
"""
import time, logging, collections

logger = logging.getLogger('api_gateway')


class LoggingMiddleware:
    """Log every request with method, path, status code, and duration."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.time()
        response = self.get_response(request)
        duration = (time.time() - start) * 1000  # ms

        logger.info(
            "[%s] %s %s → %s (%.1fms)",
            time.strftime('%Y-%m-%d %H:%M:%S'),
            request.method,
            request.get_full_path(),
            response.status_code,
            duration,
        )
        response['X-Request-Duration-Ms'] = f"{duration:.1f}"
        return response


class RateLimitMiddleware:
    """Simple in-memory rate limiter: 100 requests per minute per IP."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.requests = collections.defaultdict(list)
        self.limit = 100
        self.window = 60  # seconds

    def __call__(self, request):
        from django.http import JsonResponse

        ip = self._get_client_ip(request)
        now = time.time()

        # Clean old entries
        self.requests[ip] = [t for t in self.requests[ip] if now - t < self.window]

        if len(self.requests[ip]) >= self.limit:
            return JsonResponse(
                {
                    'error': 'Rate limit exceeded',
                    'detail': f'Max {self.limit} requests per {self.window}s',
                },
                status=429
            )

        self.requests[ip].append(now)
        response = self.get_response(request)
        response['X-RateLimit-Limit'] = str(self.limit)
        response['X-RateLimit-Remaining'] = str(self.limit - len(self.requests[ip]))
        return response

    @staticmethod
    def _get_client_ip(request):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        return xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR', '0.0.0.0')
