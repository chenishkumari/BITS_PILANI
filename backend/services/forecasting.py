"""
Forecasting service for KRYPTOS Climate Monitor
Implements Holt-Winters exponential smoothing for air quality predictions
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import math

class HoltWintersForecaster:
    """Holt-Winters exponential smoothing forecaster for environmental data"""
    
    def __init__(self, alpha: float = 0.3, beta: float = 0.1, gamma: float = 0.1, 
                 seasonal_periods: int = 24):
        """
        Initialize Holt-Winters forecaster
        
        Args:
            alpha: Level smoothing parameter (0-1)
            beta: Trend smoothing parameter (0-1)
            gamma: Seasonal smoothing parameter (0-1)
            seasonal_periods: Number of periods in seasonal cycle (24 for hourly data)
        """
        self.alpha = alpha
        self.beta = beta
        self.gamma = gamma
        self.seasonal_periods = seasonal_periods
    
    def _initialize_components(self, data: np.ndarray) -> Tuple[float, float, np.ndarray]:
        """
        Initialize level, trend, and seasonal components
        
        Args:
            data: Time series data
            
        Returns:
            Tuple of (initial_level, initial_trend, initial_seasonal)
        """
        n = len(data)
        
        # Initialize level as average of first seasonal cycle
        if n >= self.seasonal_periods:
            initial_level = np.mean(data[:self.seasonal_periods])
        else:
            initial_level = np.mean(data)
        
        # Initialize trend
        if n >= 2 * self.seasonal_periods:
            # Calculate trend as difference between first and second seasonal cycle averages
            first_cycle = np.mean(data[:self.seasonal_periods])
            second_cycle = np.mean(data[self.seasonal_periods:2*self.seasonal_periods])
            initial_trend = (second_cycle - first_cycle) / self.seasonal_periods
        else:
            initial_trend = 0.0
        
        # Initialize seasonal components
        initial_seasonal = np.zeros(self.seasonal_periods)
        
        if n >= self.seasonal_periods:
            # Calculate seasonal indices
            for i in range(self.seasonal_periods):
                seasonal_values = []
                for j in range(i, n, self.seasonal_periods):
                    if j < n:
                        seasonal_values.append(data[j])
                
                if seasonal_values:
                    initial_seasonal[i] = np.mean(seasonal_values) - initial_level
                else:
                    initial_seasonal[i] = 0.0
        
        return initial_level, initial_trend, initial_seasonal
    
    def fit_predict(self, data: np.ndarray, forecast_periods: int = 48) -> Dict:
        """
        Fit Holt-Winters model and generate forecasts
        
        Args:
            data: Historical time series data
            forecast_periods: Number of periods to forecast
            
        Returns:
            Dictionary with forecasts and model components
        """
        if len(data) < 2:
            # Not enough data for forecasting
            return self._simple_forecast(data, forecast_periods)
        
        n = len(data)
        
        # Initialize components
        level, trend, seasonal = self._initialize_components(data)
        
        # Arrays to store components
        levels = np.zeros(n)
        trends = np.zeros(n)
        seasonals = np.zeros(n)
        fitted = np.zeros(n)
        
        # Fit the model
        for t in range(n):
            # Current seasonal index
            season_idx = t % self.seasonal_periods
            
            if t == 0:
                levels[t] = level
                trends[t] = trend
                seasonals[t] = seasonal[season_idx]
                fitted[t] = level + trend + seasonal[season_idx]
            else:
                # Update level
                prev_level = levels[t-1]
                prev_trend = trends[t-1]
                prev_seasonal = seasonals[t-1] if t >= self.seasonal_periods else seasonal[season_idx]
                
                new_level = (self.alpha * (data[t] - prev_seasonal) + 
                           (1 - self.alpha) * (prev_level + prev_trend))
                
                # Update trend
                new_trend = (self.beta * (new_level - prev_level) + 
                           (1 - self.beta) * prev_trend)
                
                # Update seasonal
                if t >= self.seasonal_periods:
                    old_seasonal = seasonals[t - self.seasonal_periods]
                    new_seasonal = (self.gamma * (data[t] - new_level) + 
                                  (1 - self.gamma) * old_seasonal)
                else:
                    new_seasonal = seasonal[season_idx]
                
                levels[t] = new_level
                trends[t] = new_trend
                seasonals[t] = new_seasonal
                fitted[t] = new_level + new_trend + new_seasonal
        
        # Generate forecasts
        forecasts = []
        forecast_lower = []
        forecast_upper = []
        
        last_level = levels[-1]
        last_trend = trends[-1]
        
        # Calculate residuals for confidence intervals
        residuals = data - fitted
        residual_std = np.std(residuals) if len(residuals) > 1 else np.std(data) * 0.1
        
        for h in range(1, forecast_periods + 1):
            # Forecast point estimate
            season_idx = (n + h - 1) % self.seasonal_periods
            
            if n >= self.seasonal_periods:
                seasonal_component = seasonals[n - self.seasonal_periods + season_idx]
            else:
                seasonal_component = seasonal[season_idx]
            
            forecast = last_level + h * last_trend + seasonal_component
            
            # Confidence intervals (expanding with forecast horizon)
            confidence_factor = 1.96  # 95% confidence
            error_growth = math.sqrt(h)  # Error grows with forecast horizon
            margin = confidence_factor * residual_std * error_growth
            
            forecasts.append(max(0, forecast))  # Ensure non-negative
            forecast_lower.append(max(0, forecast - margin))
            forecast_upper.append(forecast + margin)
        
        return {
            'forecasts': forecasts,
            'lower_bounds': forecast_lower,
            'upper_bounds': forecast_upper,
            'fitted_values': fitted.tolist(),
            'residuals': residuals.tolist(),
            'model_components': {
                'level': levels.tolist(),
                'trend': trends.tolist(),
                'seasonal': seasonals.tolist()
            },
            'model_params': {
                'alpha': self.alpha,
                'beta': self.beta,
                'gamma': self.gamma,
                'seasonal_periods': self.seasonal_periods
            }
        }
    
    def _simple_forecast(self, data: np.ndarray, forecast_periods: int) -> Dict:
        """
        Simple forecast for insufficient data
        
        Args:
            data: Historical data
            forecast_periods: Number of periods to forecast
            
        Returns:
            Simple forecast dictionary
        """
        if len(data) == 0:
            base_value = 50.0  # Default baseline
        else:
            base_value = np.mean(data)
        
        # Simple seasonal pattern (higher in morning/evening)
        forecasts = []
        lower_bounds = []
        upper_bounds = []
        
        uncertainty = base_value * 0.2  # 20% uncertainty
        
        for h in range(forecast_periods):
            hour = (datetime.now().hour + h) % 24
            
            # Simple diurnal pattern
            if 6 <= hour <= 10 or 17 <= hour <= 21:
                seasonal_factor = 1.2  # Peak hours
            elif 22 <= hour or hour <= 5:
                seasonal_factor = 0.8  # Night hours
            else:
                seasonal_factor = 1.0  # Normal hours
            
            forecast = base_value * seasonal_factor
            margin = uncertainty * math.sqrt(h + 1)
            
            forecasts.append(max(0, forecast))
            lower_bounds.append(max(0, forecast - margin))
            upper_bounds.append(forecast + margin)
        
        return {
            'forecasts': forecasts,
            'lower_bounds': lower_bounds,
            'upper_bounds': upper_bounds,
            'fitted_values': data.tolist() if len(data) > 0 else [],
            'residuals': [],
            'model_components': {},
            'model_params': {'method': 'simple_seasonal'}
        }

class AirQualityForecaster:
    """Specialized forecaster for air quality parameters"""
    
    def __init__(self):
        self.pm25_forecaster = HoltWintersForecaster(alpha=0.3, beta=0.1, gamma=0.2)
        self.pm10_forecaster = HoltWintersForecaster(alpha=0.3, beta=0.1, gamma=0.2)
        self.no2_forecaster = HoltWintersForecaster(alpha=0.4, beta=0.1, gamma=0.15)
        self.o3_forecaster = HoltWintersForecaster(alpha=0.35, beta=0.1, gamma=0.25)
    
    def forecast_multiple_pollutants(self, historical_data: pd.DataFrame, 
                                   forecast_hours: int = 48) -> Dict:
        """
        Generate forecasts for multiple pollutants
        
        Args:
            historical_data: DataFrame with pollutant columns and datetime index
            forecast_hours: Number of hours to forecast
            
        Returns:
            Dictionary with forecasts for each pollutant
        """
        results = {}
        
        pollutants = {
            'pm25': self.pm25_forecaster,
            'pm10': self.pm10_forecaster,
            'no2': self.no2_forecaster,
            'o3': self.o3_forecaster
        }
        
        for pollutant, forecaster in pollutants.items():
            if pollutant in historical_data.columns:
                data = historical_data[pollutant].dropna().values
                if len(data) > 0:
                    forecast_result = forecaster.fit_predict(data, forecast_hours)
                    results[pollutant] = forecast_result
                else:
                    # Use simple forecast if no data
                    results[pollutant] = forecaster._simple_forecast(np.array([]), forecast_hours)
        
        return results
    
    def calculate_forecast_aqi(self, pollutant_forecasts: Dict) -> List[Dict]:
        """
        Calculate AQI forecasts from pollutant forecasts
        
        Args:
            pollutant_forecasts: Dictionary of pollutant forecast results
            
        Returns:
            List of AQI forecast dictionaries
        """
        aqi_forecasts = []
        
        # Get forecast length
        forecast_length = 0
        for pollutant, forecast in pollutant_forecasts.items():
            if 'forecasts' in forecast:
                forecast_length = len(forecast['forecasts'])
                break
        
        for i in range(forecast_length):
            # Extract pollutant values for this time step
            pm25 = pollutant_forecasts.get('pm25', {}).get('forecasts', [50])[i] if i < len(pollutant_forecasts.get('pm25', {}).get('forecasts', [])) else 50
            pm10 = pollutant_forecasts.get('pm10', {}).get('forecasts', [100])[i] if i < len(pollutant_forecasts.get('pm10', {}).get('forecasts', [])) else 100
            no2 = pollutant_forecasts.get('no2', {}).get('forecasts', [40])[i] if i < len(pollutant_forecasts.get('no2', {}).get('forecasts', [])) else 40
            o3 = pollutant_forecasts.get('o3', {}).get('forecasts', [50])[i] if i < len(pollutant_forecasts.get('o3', {}).get('forecasts', [])) else 50
            
            # Calculate AQI (simplified)
            aqi_pm25 = min(500, pm25 * 2)  # Simplified AQI calculation
            aqi_pm10 = min(500, pm10 * 1.5)
            overall_aqi = max(aqi_pm25, aqi_pm10)
            
            # Determine category
            if overall_aqi <= 50:
                category = "Good"
                color = "#00E400"
            elif overall_aqi <= 100:
                category = "Satisfactory"
                color = "#FFFF00"
            elif overall_aqi <= 200:
                category = "Moderate"
                color = "#FF7E00"
            elif overall_aqi <= 300:
                category = "Poor"
                color = "#FF0000"
            else:
                category = "Very Poor"
                color = "#8F3F97"
            
            # Calculate confidence (decreases with time)
            confidence = max(0.5, 0.95 - 0.01 * i)
            
            aqi_forecasts.append({
                'hour': i + 1,
                'timestamp': datetime.now() + timedelta(hours=i + 1),
                'aqi': round(overall_aqi),
                'category': category,
                'color': color,
                'confidence': round(confidence, 2),
                'pollutants': {
                    'pm25': round(pm25, 1),
                    'pm10': round(pm10, 1),
                    'no2': round(no2, 1),
                    'o3': round(o3, 1)
                }
            })
        
        return aqi_forecasts

# Global forecaster instance
forecaster = AirQualityForecaster()

def get_forecaster() -> AirQualityForecaster:
    """Get the global forecaster instance"""
    return forecaster