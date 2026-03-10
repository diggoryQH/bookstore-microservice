import jwt, datetime, requests, logging
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import User
from .serializers import (
    RegisterSerializer, LoginSerializer,
    TokenVerifySerializer, UserProfileSerializer
)

logger = logging.getLogger(__name__)

def _generate_token(user):
    payload = {
        'user_id': user.id,
        'email': user.email,
        'name': user.name,
        'role': user.role,
        'customer_id': user.customer_id,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=settings.JWT_EXPIRY_HOURS),
        'iat': datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm='HS256')

def _decode_token(token):
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


class RegisterView(APIView):
    """POST /auth/register/ — Register a new customer account."""

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

        data = ser.validated_data
        if User.objects.filter(email=data['email']).exists():
            return Response({'error': 'Email already registered'}, status=status.HTTP_409_CONFLICT)

        user = User(
            email=data['email'],
            name=data['name'],
            role='customer',
            phone=data.get('phone', ''),
            address=data.get('address', ''),
        )
        user.set_password(data['password'])
        user.save()

        # Sync with customer-service
        try:
            resp = requests.post(
                f"{settings.CUSTOMER_SERVICE_URL}/customers/",
                json={
                    'name': user.name,
                    'email': user.email,
                    'phone': user.phone,
                    'address': user.address,
                },
                timeout=5
            )
            if resp.status_code == 201:
                customer_data = resp.json()
                user.customer_id = customer_data.get('id')
                user.save()
        except requests.RequestException as e:
            logger.warning(f"Failed to sync customer creation: {e}")

        token = _generate_token(user)
        return Response({
            'token': token,
            'user': UserProfileSerializer(user).data,
            'message': 'Registration successful'
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """POST /auth/login/ — Login for customers."""

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

        data = ser.validated_data
        try:
            user = User.objects.get(email=data['email'], role='customer')
        except User.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.check_password(data['password']):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            return Response({'error': 'Account is disabled'}, status=status.HTTP_403_FORBIDDEN)

        token = _generate_token(user)
        return Response({
            'token': token,
            'user': UserProfileSerializer(user).data,
        })


class ManagerLoginView(APIView):
    """POST /auth/manager/login/ — Login for managers."""

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

        data = ser.validated_data
        try:
            user = User.objects.get(email=data['email'], role='manager')
        except User.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.check_password(data['password']):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        token = _generate_token(user)
        return Response({
            'token': token,
            'user': UserProfileSerializer(user).data,
        })


class TokenVerifyView(APIView):
    """POST /auth/verify/ — Verify a JWT token (used by API Gateway)."""

    def post(self, request):
        ser = TokenVerifySerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

        payload = _decode_token(ser.validated_data['token'])
        if payload is None:
            return Response({'valid': False, 'error': 'Invalid or expired token'},
                            status=status.HTTP_401_UNAUTHORIZED)

        return Response({
            'valid': True,
            'user_id': payload['user_id'],
            'email': payload['email'],
            'name': payload['name'],
            'role': payload['role'],
            'customer_id': payload.get('customer_id'),
        })


class ProfileView(APIView):
    """GET /auth/profile/ — Get user profile from JWT token."""

    def get(self, request):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return Response({'error': 'Token required'}, status=status.HTTP_401_UNAUTHORIZED)

        token = auth_header.split(' ', 1)[1]
        payload = _decode_token(token)
        if payload is None:
            return Response({'error': 'Invalid or expired token'},
                            status=status.HTTP_401_UNAUTHORIZED)

        try:
            user = User.objects.get(id=payload['user_id'])
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        return Response(UserProfileSerializer(user).data)


class HealthView(APIView):
    """GET /health/ — Health check endpoint."""

    def get(self, request):
        from django.db import connection
        try:
            connection.ensure_connection()
            db_status = 'connected'
        except Exception:
            db_status = 'disconnected'

        return Response({
            'service': 'auth-service',
            'status': 'healthy',
            'database': db_status,
        })


class MetricsView(APIView):
    """GET /metrics/ — Basic metrics endpoint."""

    def get(self, request):
        return Response({
            'service': 'auth-service',
            'total_users': User.objects.count(),
            'total_customers': User.objects.filter(role='customer').count(),
            'total_managers': User.objects.filter(role='manager').count(),
            'active_users': User.objects.filter(is_active=True).count(),
        })
