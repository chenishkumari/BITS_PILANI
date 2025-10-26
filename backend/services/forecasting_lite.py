"""
Lightweight forecasting service for KRYPTOS Climate Monitor
Pure Python implementation without numpy/pandas dependencies
"""

import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

class SimpleForecastingService:
    """Lightweight forecasting service using basic Python math"""
    
    def __init__(self):
        self.seasonal_periods = 24  # Hours in a day
    
    def simple_moving_average(self, data: List[float], window: int = 5) -> List[float]:
        """Calculate simple moving average"""
        if len(data) < window:
            return data[:]
        
        result = []
        for i in range(len(data)):
            if i < window - 1:
                result.append(data[i])
            else:
                avg = sum(data[i-window+1:i+1]) / window
                result.append(avg)
        
        return result
    
    def calculate_trend(self, data: List[float]) -> float:
        """Calculate simple linear trend"""
        if len(data) < 2:
            return 0.0
        
        n = len(data)
        sum_x = sum(range(n))
        sum_y = sum(data)
        sum_xy = sum(i * data[i] for i in range(n))
        sum_x2 = sum(i * i for i in range(n))
        
        if n * sum_x2 - sum_x * sum_x == 0:
            return 0.0
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
        return slope
    
    def seasonal_decompose(self, data: List[float]) -> Dict[str, List[float]]:
        """Simple seasonal decomposition"""
        if len(data) < self.seasonal_periods:
            return {
                'trend': data[:],
                'seasonal': [0.0] * len(data),
                'residual': [0.0] * len(data)
            }
        
        # Calculate trend using moving average
        trend = self.simple_moving_average(data, self.seasonal_periods)
        
        # Calculate seasonal component
        seasonal = [0.0] * len(data)
        seasonal_sums = [0.0] * self.seasonal_periods
        seasonal_counts = [0] * self.seasonal_periods
        
        for i, value in enumerate(data):
            if i < len(trend):
                detrended = value - trend[i]
                season_idx = i % self.seasonal_periods
                seasonal_sums[season_idx] += detrended
                seasonal_counts[season_idx] += 1
        
        # Average seasonal components
        seasonal_avg = []
        for i in range(self.seasonal_periods):
            if seasonal_counts[i] > 0:
                seasonal_avg.append(seasonal_sums[i] / seasonal_counts[i])
            else:
                seasonal_avg.append(0.0)
        
        # Apply seasonal pattern
        for i in range(len(data)):
            seasonal[i] = seasonal_avg[i % self.seasonal_periods]
        
        # Calculate residual
        residual = []
        for i in range(len(data)):
            res = data[i] - trend[i] - seasonal[i]
            residual.append(res)
        
        return {
            'trend': trend,
            'seasonal': seasonal,
            'residual': residual
        }
    
    def forecast_aqi(self, historical_data: List[Dict], hours_ahead: int = 48) -> Dict:
        """Generate AQI forecast using simple methods"""
        if not historical_data:
            return self._default_forecast(hours_ahead)
        
        # Extract PM2.5 values (primary AQI component)
        pm25_values = []
        for record in historical_data[-168:]:  # Last 7 days
            if 'pm25' in record and record['pm25'] is not None:
                pm25_values.append(float(record['pm25']))
        
        if len(pm25_values) < 5:
            return self._default_forecast(hours_ahead)
        
        # Decompose the time series
        decomposition = self.seasonal_decompose(pm25_values)
        
        # Calculate trend
        trend_slope = self.calculate_trend(decomposition['trend'][-24:])  # Last day trend
        
        # Get recent values
        recent_level = sum(pm25_values[-5:]) / 5  # Average of last 5 hours
        seasonal_pattern = decomposition['seasonal'][-self.seasonal_periods:]
        
        # Generate forecasts
        forecasts = []
        lower_bounds = []
        upper_bounds = []
        
        base_uncertainty = self._calculate_uncertainty(decomposition['residual'])
        
        for h in range(1, hours_ahead + 1):
            # Trend component
            trend_component = trend_slope * h
            
            # Seasonal component
            season_idx = (len(pm25_values) + h - 1) % self.seasonal_periods
            seasonal_component = seasonal_pattern[season_idx]
            
            # Base forecast
            forecast = recent_level + trend_component + seasonal_component
            
            # Add some realistic variation
            hour_of_day = (datetime.now().hour + h) % 24
            if 7 <= hour_of_day <= 10 or 18 <= hour_of_day <= 21:
                forecast *= 1.15  # Peak hours
            elif 22 <= hour_of_day or hour_of_day <= 5:
                forecast *= 0.85  # Night hours
            
            # Ensure realistic bounds
            forecast = max(10, min(300, forecast))
            
            # Calculate confidence intervals
            uncertainty = base_uncertainty * math.sqrt(h)
            margin = 1.96 * uncertainty  # 95% confidence
            
            forecasts.append(round(forecast, 1))
            lower_bounds.append(max(0, round(forecast - margin, 1)))
            upper_bounds.append(round(forecast + margin, 1))
        
        # Convert to AQI and add metadata
        aqi_forecasts = []
        for i, pm25 in enumerate(forecasts):
            aqi = self._pm25_to_aqi(pm25)
            timestamp = datetime.now() + timedelta(hours=i+1)
            
            aqi_forecasts.append({
                'timestamp': timestamp.isoformat(),
                'aqi': aqi['aqi'],
                'category': aqi['category'],
                'pm25': pm25,
                'confidence_lower': self._pm25_to_aqi(lower_bounds[i])['aqi'],
                'confidence_upper': self._pm25_to_aqi(upper_bounds[i])['aqi']
            })
        
        return {
            'forecasts': aqi_forecasts,
            'model_info': {
                'method': 'seasonal_decomposition',
                'data_points': len(pm25_values),
                'trend_slope': round(trend_slope, 4),
                'base_uncertainty': round(base_uncertainty, 2)
            }
        }
    
    def _calculate_uncertainty(self, residuals: List[float]) -> float:
        """Calculate uncertainty from residuals"""
        if len(residuals) < 2:
            return 10.0  # Default uncertainty
        
        # Calculate standard deviation
        mean_residual = sum(residuals) / len(residuals)
        variance = sum((r - mean_residual) ** 2 for r in residuals) / (len(residuals) - 1)
        std_dev = math.sqrt(variance)
        
        return max(5.0, std_dev)  # Minimum uncertainty of 5
    
    def _pm25_to_aqi(self, pm25: float) -> Dict:
        """Convert PM2.5 to AQI using Indian standards"""
        if pm25 <= 30:
            aqi = pm25 * 50 / 30
            category = "Good"
        elif pm25 <= 60:
            aqi = 50 + (pm25 - 30) * 50 / 30
            category = "Satisfactory"
        elif pm25 <= 90:
            aqi = 100 + (pm25 - 60) * 100 / 30
            category = "Moderate"
        elif pm25 <= 120:
            aqi = 200 + (pm25 - 90) * 100 / 30
            category = "Poor"
        else:
            aqi = min(500, 300 + (pm25 - 120) * 200 / 120)
            category = "Very Poor"
        
        return {
            'aqi': round(aqi),
            'category': category
        }
    
    def _default_forecast(self, hours_ahead: int) -> Dict:
        """Generate default forecast when no data available"""
        forecasts = []
        base_aqi = 85  # Typical Delhi AQI
        
        for h in range(1, hours_ahead + 1):
            hour_of_day = (datetime.now().hour + h) % 24
            
            # Simple diurnal pattern
            if 7 <= hour_of_day <= 10 or 18 <= hour_of_day <= 21:
                aqi = base_aqi * 1.2  # Peak hours
            elif 22 <= hour_of_day or hour_of_day <= 5:
                aqi = base_aqi * 0.8  # Night hours
            else:
                aqi = base_aqi
            
            # Add some variation
            aqi += (h % 3 - 1) * 5  # Small variation
            aqi = max(50, min(200, aqi))
            
            timestamp = datetime.now() + timedelta(hours=h)
            category = "Moderate" if aqi <= 100 else "Poor"
            
            forecasts.append({
                'timestamp': timestamp.isoformat(),
                'aqi': round(aqi),
                'category': category,
                'pm25': round(aqi * 0.6),  # Rough PM2.5 estimate
                'confidence_lower': round(aqi * 0.8),
                'confidence_upper': round(aqi * 1.2)
            })
        
        return {
            'forecasts': forecasts,
            'model_info': {
                'method': 'default_pattern',
                'note': 'Using default diurnal pattern due to insufficient data'
            }
        }

# Global instance
forecaster = SimpleForecastingService()

def get_forecaster():
    """Get the global forecaster instance"""
    return forecaster