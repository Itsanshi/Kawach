"""
Routes package initialization
"""

from . import admin_routes, rules_routes, models_routes, system_routes
from . import async_inference_routes, datasets_routes, retrain_routes, reports_routes

__all__ = [
    'admin_routes',
    'rules_routes',
    'models_routes',
    'system_routes',
    'async_inference_routes',
    'datasets_routes',
    'retrain_routes',
    'reports_routes'
]
