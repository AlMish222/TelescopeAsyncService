from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import uuid
from calculator.services.accuracy_calculator import AccuracyCalculator

calculator = AccuracyCalculator()

@api_view(['POST'])
def calculate_accuracy(request):
    """
    Запуск асинхронного расчёта точности для звёзд в заявке
    
    Ожидает JSON (от Go):
    {
        "observation_id": 123,
        "auth_token": "user_token_here",
        "async_token": "async_secret_2024"
    }
    
    Возвращает 200 сразу, расчёт выполняется в фоне
    """
    required_fields = ['observation_id', 'auth_token', 'async_token']
    
    # Проверяем наличие полей
    for field in required_fields:
        if field not in request.data:
            return Response(
                {"error": f"Missing required field: {field}"},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    observation_id = request.data['observation_id']
    auth_token = request.data['auth_token']  # user token для доступа к Go
    async_token = request.data['async_token']  # секретный токен
    
    # Проверяем async_token
    if async_token != "async_secret_2024":
        return Response(
            {"error": "Invalid async token"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    # Проверяем типы
    if not isinstance(observation_id, int) or observation_id <= 0:
        return Response(
            {"error": "observation_id must be a positive integer"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Запускаем расчёт в фоне
    try:
        task_id = str(uuid.uuid4())[:8]
        print(f"Starting async calculation task {task_id} for observation {observation_id}")
        
        calculator.schedule_calculation(observation_id, auth_token)
        
        return Response({
            "message": "Calculation started successfully",
            "task_id": task_id,
            "observation_id": observation_id,
            "status": "processing",
            "estimated_time": "5-10 seconds",
            "note": "Results will be saved automatically when ready"
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"Error scheduling calculation: {e}")
        return Response(
            {"error": "Failed to start calculation"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

# УБЕДИТЕСЬ, ЧТО ЭТА ФУНКЦИЯ ЕСТЬ И НАЗЫВАЕТСЯ ТАК ЖЕ!
@api_view(['GET'])
def health_check(request):
    """Проверка работоспособности сервиса"""
    return Response({
        "status": "ok",
        "service": "telescope-accuracy-calculator",
        "version": "1.0",
        "endpoint": "/api/calculate/",
        "description": "Асинхронный сервис расчёта точности наблюдений"
    }, status=status.HTTP_200_OK)