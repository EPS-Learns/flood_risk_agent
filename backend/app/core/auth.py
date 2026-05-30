import ee
from .config import settings

def init_gee():
    try:
        ee.Initialize(project=settings.EE_PROJECT)
        print("GEE initialized.")
    except Exception:
        ee.Authenticate()
        ee.Initialize(project=settings.EE_PROJECT)
        print("GEE initialized after auth.")