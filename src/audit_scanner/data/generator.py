import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_transactions(num_records: int = 10000) -> pd.DataFrame:
    """Генерирует DataFrame с транзакциями и аномалиями."""
    np.random.seed(42)
    
    # 80% нормальных данных
    amounts_normal = np.random.lognormal(mean=10, sigma=1.5, size=int(num_records * 0.8))
    
    # 20% сфабрикованных (для слома Бенфорда)
    fake_amounts = []
    for _ in range(int(num_records * 0.2)):
        first_digit = np.random.choice([5, 6, 7, 8, 9]) 
        remaining = np.random.randint(0, 99999)
        fake_amounts.append(first_digit * 100000 + remaining)
        
    specific_anomalies = [100000, 100000, 500000, 900000, 599000, 595000]
    
    amounts = np.concatenate([amounts_normal, fake_amounts, specific_anomalies])
    
    dates = []
    for _ in range(len(amounts)):
        if np.random.rand() > 0.98:  # 2% ночью
            dates.append(datetime(2026, 11, 1) + timedelta(days=np.random.randint(0, 30), hours=np.random.randint(0, 5)))
        else:
            dates.append(datetime(2026, 11, 1) + timedelta(days=np.random.randint(0, 30), hours=np.random.randint(9, 18)))
            
    return pd.DataFrame({
        'amount': amounts, 
        'date': dates, 
        'counterparty': ['ООО Ромашка'] * len(amounts)
    })