"""
OpenAQ API service for KRYPTOS Climate Monitor
Handles real-time air quality data fetching with fallback to simulated data
"""

import httpx
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import os
from .simulation import get_simulator

class OpenAQService:
    """Service for fetching air quality data from OpenAQ API"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize OpenAQ service
        
        Args:
            api_key: OpenAQ API key (optional)
        """
        self.api_key = api_key or os.getenv('OPENAQ_KEY')
        self.base_url = "https://api.openaq.org/v3"
        self.timeout = 10.0
        self.max_retries = 3
        
        # Headers for API requests
        self.headers = {
            'Accept': 'application/json',
            'User-Agent': 'KRYPTOS-Climate-Monitor/1.0'
        }
        
        if self.api_key:
            self.headers['X-API-Key'] = self.api_key
        
        # Delhi bounding box
        self.delhi_bounds = {
            'coordinates': '76.8388,28.4041,77.3462,28.8836'  # lon_min,lat_min,lon_max,lat_max
        }
    
    async def _make_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """
        Make HTTP request to OpenAQ API with retries
        
        Args:
            endpoint: API endpoint
            params: Query parameters
            
        Returns:
            API response data or None if failed
        """
        if params is None:
            params = {}
        
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(url, headers=self.headers, params=params)
                    
                    if response.status_code == 200:
                        return response.json()
                    elif response.status_code == 429:  # Rate limited
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    else:
                        print(f"OpenAQ API error: {response.status_code} - {response.text}")
                        return None
                        
            except httpx.TimeoutException:
                print(f"OpenAQ API timeout (attempt {attempt + 1})")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(1)
                continue
            except Exception as e:
                print(f"OpenAQ API error: {str(e)}")
                return None
        
        return None
    
    async def get_locations_in_delhi(self) -> List[Dict]:
        """
        Get all monitoring locations in Delhi
        
        Returns:
            List of location dictionaries
        """
        params = {
            'bbox': self.delhi_bounds['coordinates'],
            'limit': 100,
            'page': 1
        }
        
        try:
            response = await self._make_request('locations', params)
            if response and 'results' in response:
                return response['results']
        except Exception as e:
            print(f"Error fetching Delhi locations: {str(e)}")
        
        return []
    
    async def get_latest_measurements(self, location_id: Optional[int] = None) -> List[Dict]:
        """
        Get latest measurements for Delhi or specific location
        
        Args:
            location_id: Specific location ID (optional)
            
        Returns:
            List of measurement dictionaries
        """
        params = {
            'limit': 1000,
            'page': 1,
            'order_by': 'datetime',
            'sort_order': 'desc'
        }
        
        if location_id:
            params['location_id'] = location_id
        else:
            params['bbox'] = self.delhi_bounds['coordinates']
        
        try:
            response = await self._make_request('measurements', params)
            if response and 'results' in response:
                return response['results']
        except Exception as e:
            print(f"Error fetching measurements: {str(e)}")
        
        return []
    
    async def get_measurements_for_coordinates(self, lat: float, lon: float, 
                                            radius_km: float = 10) -> List[Dict]:
        """
        Get measurements near specific coordinates
        
        Args:
            lat: Latitude
            lon: Longitude
            radius_km: Search radius in kilometers
            
        Returns:
            List of measurement dictionaries
        """
        # Create bounding box around coordinates
        # Rough conversion: 1 degree ≈ 111 km
        lat_delta = radius_km / 111.0
        lon_delta = radius_km / (111.0 * abs(math.cos(math.radians(lat))))
        
        bbox = f"{lon - lon_delta},{lat - lat_delta},{lon + lon_delta},{lat + lat_delta}"
        
        params = {
            'bbox': bbox,
            'limit': 100,
            'page': 1,
            'order_by': 'datetime',
            'sort_order': 'desc'
        }
        
        try:
            response = await self._make_request('measurements', params)
            if response and 'results' in response:
                return response['results']
        except Exception as e:
            print(f"Error fetching measurements for coordinates: {str(e)}")
        
        return []
    
    def _process_measurements(self, measurements: List[Dict]) -> Dict[str, Any]:
        """
        Process raw OpenAQ measurements into standardized format
        
        Args:
            measurements: Raw measurement data from OpenAQ
            
        Returns:
            Processed measurement data
        """
        if not measurements:
            return {}
        
        # Group measurements by parameter
        parameter_data = {}
        latest_timestamp = None
        location_info = None
        
        for measurement in measurements:
            parameter = measurement.get('parameter', {}).get('name', '').lower()
            value = measurement.get('value')
            unit = measurement.get('parameter', {}).get('units')
            timestamp = measurement.get('date', {}).get('utc')
            
            if parameter and value is not None:
                if parameter not in parameter_data:
                    parameter_data[parameter] = []
                
                parameter_data[parameter].append({
                    'value': value,
                    'unit': unit,
                    'timestamp': timestamp
                })
            
            # Get location info from first measurement
            if location_info is None and 'coordinates' in measurement:
                location_info = {
                    'latitude': measurement['coordinates'].get('latitude'),
                    'longitude': measurement['coordinates'].get('longitude'),
                    'location_name': measurement.get('location', {}).get('name', 'Unknown')
                }
            
            # Track latest timestamp
            if timestamp and (latest_timestamp is None or timestamp > latest_timestamp):
                latest_timestamp = timestamp
        
        # Get most recent value for each parameter
        processed_data = {
            'timestamp': latest_timestamp,
            'location': location_info,
            'source': 'OpenAQ',
            'parameters': {}
        }
        
        for parameter, values in parameter_data.items():
            if values:
                # Sort by timestamp and get latest
                values.sort(key=lambda x: x['timestamp'] or '', reverse=True)
                latest_value = values[0]
                processed_data['parameters'][parameter] = {
                    'value': latest_value['value'],
                    'unit': latest_value['unit'],
                    'timestamp': latest_value['timestamp']
                }
        
        return processed_data

class WeatherService:
    """Service for fetching weather data from OpenWeather API"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize weather service
        
        Args:
            api_key: OpenWeather API key (optional)
        """
        self.api_key = api_key or os.getenv('OPENWEATHER_KEY')
        self.base_url = "https://api.openweathermap.org/data/2.5"
        self.timeout = 10.0
        self.max_retries = 3
    
    async def get_current_weather(self, lat: float, lon: float) -> Optional[Dict]:
        """
        Get current weather for coordinates
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Weather data dictionary or None
        """
        if not self.api_key:
            return None
        
        params = {
            'lat': lat,
            'lon': lon,
            'appid': self.api_key,
            'units': 'metric'
        }
        
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(f"{self.base_url}/weather", params=params)
                    
                    if response.status_code == 200:
                        data = response.json()
                        return {
                            'temperature': data['main']['temp'],
                            'humidity': data['main']['humidity'],
                            'pressure': data['main']['pressure'],
                            'wind_speed': data['wind'].get('speed', 0),
                            'wind_direction': data['wind'].get('deg', 0),
                            'description': data['weather'][0]['description'],
                            'timestamp': datetime.now().isoformat(),
                            'source': 'OpenWeather'
                        }
                    else:
                        print(f"OpenWeather API error: {response.status_code}")
                        return None
                        
            except Exception as e:
                print(f"Weather API error: {str(e)}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(1)
                continue
        
        return None

class DataIntegrationService:
    """Service that integrates live API data with simulated fallbacks"""
    
    def __init__(self):
        self.openaq = OpenAQService()
        self.weather = WeatherService()
        self.simulator = get_simulator()
    
    async def get_comprehensive_data(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Get comprehensive environmental data with live API + simulated fallbacks
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Complete environmental data dictionary
        """
        result = {
            'coordinates': {'latitude': lat, 'longitude': lon},
            'timestamp': datetime.now().isoformat(),
            'data_sources': {},
            'air_quality': {},
            'weather': {},
            'water_quality': {},
            'infrastructure': {}
        }
        
        # Try to get live air quality data
        try:
            live_measurements = await self.openaq.get_measurements_for_coordinates(lat, lon)
            if live_measurements:
                processed_aq = self.openaq._process_measurements(live_measurements)
                if processed_aq.get('parameters'):
                    result['air_quality'].update(processed_aq['parameters'])
                    result['data_sources']['air_quality'] = 'OpenAQ'
        except Exception as e:
            print(f"Error fetching live air quality data: {str(e)}")
        
        # Try to get live weather data
        try:
            live_weather = await self.weather.get_current_weather(lat, lon)
            if live_weather:
                result['weather'].update(live_weather)
                result['data_sources']['weather'] = 'OpenWeather'
        except Exception as e:
            print(f"Error fetching live weather data: {str(e)}")
        
        # Fill missing data with simulated values
        nearest_stations = self.simulator.get_nearest_stations(lat, lon, 5)
        if nearest_stations:
            # Generate current simulated data for nearest station
            station_data = self.simulator.generate_hourly_data(
                nearest_stations[0]['id'], hours_back=1
            )
            
            if not station_data.empty:
                latest_sim = station_data.iloc[-1]
                
                # Fill missing air quality parameters
                aq_params = ['pm25', 'pm10', 'no2', 'so2', 'o3', 'co']
                for param in aq_params:
                    if param not in result['air_quality'] and param in latest_sim:
                        result['air_quality'][param] = {
                            'value': latest_sim[param],
                            'unit': 'µg/m³' if param != 'co' else 'mg/m³',
                            'timestamp': latest_sim['timestamp'].isoformat()
                        }
                        if 'air_quality' not in result['data_sources']:
                            result['data_sources']['air_quality'] = 'Simulated'
                
                # Fill missing weather parameters
                weather_params = ['temperature', 'humidity', 'wind_speed', 'pressure']
                for param in weather_params:
                    if param not in result['weather'] and param in latest_sim:
                        result['weather'][param] = latest_sim[param]
                        if 'weather' not in result['data_sources']:
                            result['data_sources']['weather'] = 'Simulated'
                
                # Add water quality (always simulated for now)
                water_params = ['ph', 'dissolved_oxygen', 'turbidity', 'tds']
                for param in water_params:
                    if param in latest_sim:
                        result['water_quality'][param] = {
                            'value': latest_sim[param],
                            'unit': self._get_water_unit(param),
                            'timestamp': latest_sim['timestamp'].isoformat()
                        }
                result['data_sources']['water_quality'] = 'Simulated'
                
                # Add infrastructure risk
                result['infrastructure']['risk_score'] = {
                    'value': latest_sim['infrastructure_risk'],
                    'category': self._get_risk_category(latest_sim['infrastructure_risk']),
                    'timestamp': latest_sim['timestamp'].isoformat()
                }
                result['data_sources']['infrastructure'] = 'Simulated'
        
        # Calculate AQI if we have PM data
        if 'pm25' in result['air_quality'] and 'pm10' in result['air_quality']:
            pm25_val = result['air_quality']['pm25']['value']
            pm10_val = result['air_quality']['pm10']['value']
            no2_val = result['air_quality'].get('no2', {}).get('value', 40)
            so2_val = result['air_quality'].get('so2', {}).get('value', 15)
            o3_val = result['air_quality'].get('o3', {}).get('value', 55)
            
            aqi_data = self.simulator.calculate_aqi(pm25_val, pm10_val, no2_val, so2_val, o3_val)
            result['air_quality']['aqi'] = aqi_data
        
        return result
    
    def _get_water_unit(self, parameter: str) -> str:
        """Get unit for water quality parameter"""
        units = {
            'ph': 'pH',
            'dissolved_oxygen': 'mg/L',
            'turbidity': 'NTU',
            'tds': 'mg/L'
        }
        return units.get(parameter, '')
    
    def _get_risk_category(self, risk_score: float) -> str:
        """Get risk category from score"""
        if risk_score < 0.3:
            return 'Low'
        elif risk_score < 0.6:
            return 'Medium'
        else:
            return 'High'

# Global service instance
integration_service = DataIntegrationService()

def get_integration_service() -> DataIntegrationService:
    """Get the global integration service instance"""
    return integration_service