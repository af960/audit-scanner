import pandas as pd
import sqlite3
from .. import config

def find_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Поиск полных дублей по сумме."""
    return df[df.duplicated(subset=['amount'], keep=False)]

def check_benford(df: pd.DataFrame) -> list:
    """Проверка распределения первых цифр по закону Бенфорда."""
    first_digits = df['amount'].astype(str).str.replace('.', '', 1).str[0]
    first_digits = first_digits[first_digits.isin([str(i) for i in range(1, 10)])]
    actual_dist = first_digits.value_counts(normalize=True).sort_index() * 100
    
    benford_expected = {'1': 30.1, '2': 17.6, '3': 12.5, '4': 9.7, '5': 7.9, 
                        '6': 6.7, '7': 5.8, '8': 5.1, '9': 4.6}
    
    anomalies = []
    for digit, expected in benford_expected.items():
        actual = actual_dist.get(digit, 0.0)
        if abs(actual - expected) > config.BENFORD_DEVIATION_THRESHOLD:
            anomalies.append({'digit': digit, 'actual': actual, 'expected': expected})
    return anomalies

def find_split_payments(df: pd.DataFrame) -> pd.DataFrame:
    """Поиск дробления платежей (чуть ниже лимита)."""
    return df[(df['amount'] >= config.SPLIT_PAYMENT_LIMIT - 50000) & 
              (df['amount'] < config.SPLIT_PAYMENT_LIMIT)]

def find_round_amounts(df: pd.DataFrame) -> pd.DataFrame:
    """Поиск идеально круглых сумм."""
    return df[(df['amount'] % config.ROUND_AMOUNT_THRESHOLD == 0) & 
              (df['amount'] >= config.ROUND_AMOUNT_THRESHOLD)]

def find_off_hours(df: pd.DataFrame) -> pd.DataFrame:
    """Поиск операций в выходные и ночью."""
    if 'date' not in df.columns:
        return pd.DataFrame()
    
    df_copy = df.copy()
    df_copy['day_of_week'] = df_copy['date'].dt.dayofweek
    df_copy['hour'] = df_copy['date'].dt.hour
    
    return df_copy[((df_copy['day_of_week'] >= 5) | (df_copy['hour'] < config.OFF_HOURS_TIME_START)) & 
                   (df_copy['amount'] > config.OFF_HOURS_AMOUNT_THRESHOLD)]

def run_sql_audit(df: pd.DataFrame) -> dict:
    """Выполняет SQL-запросы к датафрейму через встроенную SQLite."""
    # Создаем базу данных в оперативной памяти
    conn = sqlite3.connect(':memory:')
    cursor = conn.cursor()
    
    # Загружаем наш датафрейм в базу как таблицу 'transactions'
    df.to_sql('transactions', conn, index=False)

    # Запрос 1: Поиск дублей (GROUP BY + HAVING)
    query_1 = "SELECT amount, COUNT(*) as count_ops FROM transactions GROUP BY amount HAVING count_ops > 1 LIMIT 5;"
    cursor.execute(query_1)
    duplicates = cursor.fetchall()

    # Запрос 2: Крупные транзакции (WHERE)
    query_2 = "SELECT amount, date FROM transactions WHERE amount >= 900000 LIMIT 3;"
    cursor.execute(query_2)
    large_tx = cursor.fetchall()

    conn.close()

    # Возвращаем результаты в виде словаря
    return {
        "query_1": query_1,
        "duplicates": duplicates,
        "query_2": query_2,
        "large_tx": large_tx
    }