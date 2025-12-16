import time
import random
import math
import requests
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=3)

class AccuracyCalculator:
    def __init__(self):
        self.main_service_url = "http://localhost:9005/api"
        self.async_token = "async_secret_2024"  # Токен для отправки результатов в Go
    
    def calculate_for_star(self, star_data, observation_data):
        """Реализация вашей формулы из Go"""
        observer_latitude = observation_data.get('observer_latitude', 0)
        observer_longitude = observation_data.get('observer_longitude', 0)
        delta = abs(observer_latitude - observer_longitude)
        
        ra = star_data.get('ra', 0) or star_data.get('RA', 0)
        dec = star_data.get('dec', 0) or star_data.get('Dec', 0)
        
        # Ваша формула: √(RA² + Dec²) * (1 + |широта - долгота| / 180)
        value = math.sqrt(math.pow(ra, 2) + math.pow(dec, 2)) * (1 + delta/180)
        
        return round(value * 100) / 100  # Округляем до сотых
    
    def get_observation_data(self, observation_id, auth_token):
        """Получение данных заявки с основного сервера"""
        try:
            url = f"{self.main_service_url}/telescopeObservations/{observation_id}"
            headers = {
                'Authorization': f'Bearer {auth_token}',
                'Content-Type': 'application/json'
            }
            
            print(f"Fetching observation {observation_id} from {url}")
            print(f"Using auth token: {auth_token[:20]}...")
            
            response = requests.get(url, headers=headers, timeout=10)
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Successfully fetched observation {observation_id}")
                print(f"Data keys: {list(data.keys())}")
                
                # ОТЛАДКА: посмотрим что пришло
                import json as json_module
                print(f"Full response (first 500 chars): {json_module.dumps(data)[:500]}")
                
                # Преобразуем формат под Django
                stars = []
                stars_data = data.get('stars', [])
                
                print(f"Found {len(stars_data)} stars in response")
                
                for i, star in enumerate(stars_data[:3]):  # Выведем первые 3 для отладки
                    print(f"  Star {i+1}: {star.get('starId', 'no id')}, "
                        f"RA: {star.get('ra', 'no ra')}, "
                        f"Dec: {star.get('dec', 'no dec')}")
                
                for star in stars_data:
                    star_id = star.get('starId')
                    if star_id:
                        stars.append({
                            'star_id': star_id,
                            'ra': star.get('ra', 0),
                            'dec': star.get('dec', 0),
                            'star_name': star.get('starName', ''),
                            'quantity': star.get('quantity', 1),
                            'result_value': star.get('resultValue')  # Может быть null
                        })
                
                result = {
                    'observer_latitude': data.get('observerLatitude'),
                    'observer_longitude': data.get('observerLongitude'),
                    'stars': stars,
                    'status': data.get('status', 'unknown')
                }
                
                print(f"Processed {len(stars)} stars for calculation")
                return result
            else:
                error_text = response.text[:200] if response.text else "No response body"
                print(f"Error fetching observation {observation_id}: {response.status_code}")
                print(f"Error details: {error_text}")
                return None
                
        except Exception as e:
            print(f"Exception in get_observation_data: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def send_results(self, observation_id, results):
        print(f"Sending {len(results)} results to Go server...")
        print(f"Using async token: {self.async_token}")
        
        url = f"{self.main_service_url}/telescopeObservations/{observation_id}/accuracy-results"
        payload = {
            "auth_token": self.async_token,
            "results": results
        }
        
        import json
        print(f"Payload: {json.dumps(payload, indent=2)}")
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            print(f"Response status: {response.status_code}")
            print(f"Response body: {response.text}")
            return response.status_code == 200
        except Exception as e:
            print(f"Error: {e}")
            return False
    
    def process_observation(self, observation_id, auth_token):
        """Основная функция обработки"""
        print(f"Starting async calculation for observation {observation_id}")
        
        # 1. Получаем данные заявки
        data = self.get_observation_data(observation_id, auth_token)
        if not data:
            print(f"No data for observation {observation_id}")
            return False
        
        # 2. Имитация долгого расчёта (5-10 секунд)
        delay = random.uniform(5, 10)
        print(f"Simulating calculation delay: {delay:.1f} seconds")
        time.sleep(delay)
        
        # 3. Подготавливаем данные наблюдения
        observation_data = {
            'observer_latitude': data.get('ObserverLatitude', 0) or data.get('observer_latitude', 0),
            'observer_longitude': data.get('ObserverLongitude', 0) or data.get('observer_longitude', 0)
        }
        
        # 4. Получаем звёзды (из разных возможных полей)
        stars = []
        if data.get('Stars'):
            stars = data['Stars']
        elif data.get('stars'):
            stars = data['stars']
        elif data.get('TelescopeObservationStars'):
            stars = data['TelescopeObservationStars']
        elif data.get('telescope_observation_stars'):
            stars = data['telescope_observation_stars']
        
        # 5. Расчёт для каждой звезды
        results = []
        for star in stars:
            star_id = star.get('StarID') or star.get('star_id') or star.get('starID')
            if star_id:
                # Если есть объект Star внутри
                star_data = star.get('Star') or star.get('star') or star
                
                result_value = self.calculate_for_star(star_data, observation_data)
                results.append({
                    "star_id": star_id,
                    "result_value": result_value
                })
        
        print(f"Calculated {len(results)} results for observation {observation_id}")
        
        # 6. Отправка результатов
        if results:
            success = self.send_results(observation_id, results)
            if success:
                print(f"Successfully processed observation {observation_id}")
            return success
        
        return False
    
    def schedule_calculation(self, observation_id, auth_token):
        """Запуск расчёта в отдельном потоке"""
        future = executor.submit(self.process_observation, observation_id, auth_token)
        
        def callback(f):
            try:
                success = f.result()
                if success:
                    print(f"Calculation completed successfully for observation {observation_id}")
                else:
                    print(f"Calculation failed for observation {observation_id}")
            except Exception as e:
                print(f"Calculation error for observation {observation_id}: {e}")
        
        future.add_done_callback(callback)
        return future