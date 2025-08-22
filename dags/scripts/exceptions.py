# dags/scripts/exceptions.py

class ApiLimitError(Exception):
    """Custom exception for Alpha Vantage API rate limits or premium endpoint notices."""
    pass