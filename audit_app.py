import sys
import pandas as pd
import numpy as np
import time
import sqlite3
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QTextEdit, QFileDialog, QMessageBox, QLabel, QFrame)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt

class AuditApp(QWidget):
    def __init__(self):
        super().__init__()
        self.df = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Sber Audit Scanner')
        self.resize(1000, 800)
        
        # ==========================================
        # КОРПОРАТИВНЫЙ ДИЗАЙН (QSS)
        # ==========================================
        self.setStyleSheet("""
            QWidget {
                background-color: #F4F6F8; /* Мягкий светло-серый фон */
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            /* Карточка шапки */
            QFrame#header_frame {
                background-color: #FFFFFF;
                border-radius: 10px;
                border: 1px solid #E1E4E8;
            }
            /* Кнопки */
            QPushButton {
                background-color: #21A038; 
                color: #FFFFFF; 
                border-radius: 6px;
                padding: 12px 20px;
                font-size: 14px;
                font-weight: 600;
                border: none;
            }
            QPushButton:hover { background-color: #1B862E; }
            QPushButton:pressed { background-color: #146823; }
            QPushButton:disabled { background-color: #E4E6EB; color: #A0A0A0; }
            
            /* Темная консоль */
            QTextEdit {
                background-color: #1E1E1E; 
                color: #D4D4D4; 
                border-radius: 8px;
                padding: 15px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 13px;
                border: 1px solid #333333;
            }
        """)

        # Основной слой
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(25, 25, 25, 25)

        # --- ШАПКА ---
        header_frame = QFrame()
        header_frame.setObjectName("header_frame")
        header_main_layout = QHBoxLayout(header_frame)
        header_main_layout.setContentsMargins(15, 15, 15, 15)
        
        # Иконка (галочка)
        logo_label = QLabel("✔")
        logo_label.setStyleSheet("color: #21A038; font-size: 40px; font-weight: bold;")
        header_main_layout.addWidget(logo_label)
        
        # Контейнер для текста (чтобы заголовок и подзаголовок стояли ровно друг под другом)
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2) # Маленький отступ между строками
        
        title = QLabel('Аудит-Сканер транзакций')
        title.setFont(QFont('Segoe UI', 20, QFont.Bold))
        title.setStyleSheet("color: #1E1E1E;") # Почти черный
        text_layout.addWidget(title)
        
        subtitle = QLabel('Инструмент цифрового аудита (Python + SQL)')
        subtitle.setFont(QFont('Segoe UI', 11))
        subtitle.setStyleSheet("color: #555555;") # Графитовый серый
        text_layout.addWidget(subtitle)
        
        header_main_layout.addLayout(text_layout)
        header_main_layout.addStretch() # Прижимает всё влево
        
        layout.addWidget(header_frame)

        # --- ПАНЕЛЬ КНОПОК ---
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.btn_gen = QPushButton('1. Сгенерировать 10 000 транзакций')
        self.btn_gen.clicked.connect(self.generate_test_data)
        btn_layout.addWidget(self.btn_gen)

        self.btn_load = QPushButton('2. Загрузить CSV')
        self.btn_load.clicked.connect(self.load_file)
        btn_layout.addWidget(self.btn_load)

        self.btn_run = QPushButton('3. АУДИТ (Pandas)')
        self.btn_run.clicked.connect(self.run_audit)
        self.btn_run.setEnabled(False) 
        btn_layout.addWidget(self.btn_run)

        self.btn_sql = QPushButton('4. АУДИТ (SQL)')
        self.btn_sql.clicked.connect(self.run_sql_audit)
        self.btn_sql.setEnabled(False) 
        btn_layout.addWidget(self.btn_sql)

        layout.addLayout(btn_layout)

        # --- ОКНО ВЫВОДА РЕЗУЛЬТАТОВ ---
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        layout.addWidget(self.log_area)

        # --- ФУТЕР ---
        footer_layout = QHBoxLayout()
        signature = QLabel("Разработал: Федоров Артём Александрович © 2026")
        signature.setStyleSheet("color: #888888; font-size: 12px;")
        footer_layout.addWidget(signature)
        footer_layout.addStretch()
        layout.addLayout(footer_layout)

        self.setLayout(layout)
        self.log("Система готова к работе. Загрузите файл для активации кнопок аудита.", "#00FF00")

    def log(self, message, color="#D4D4D4"):
        self.log_area.append(f'<span style="color:{color};">{message}</span>')

    def format_rows(self, df_subset):
        rows = [str(i + 1) for i in df_subset.index[:5]]
        rows_str = ", ".join(rows)
        if len(df_subset) > 5:
            rows_str += f" ... (и еще {len(df_subset) - 5} строк)"
        return rows_str

    def generate_test_data(self):
        self.log("\nГенерация 10 000 транзакций...", "#00FF00")
        np.random.seed(42)
        amounts_normal = np.random.lognormal(mean=10, sigma=1.5, size=8000)
        fake_amounts = []
        for _ in range(1800):
            first_digit = np.random.choice([5, 6, 7, 8, 9]) 
            remaining = np.random.randint(0, 99999)
            fake_amounts.append(first_digit * 100000 + remaining)
        specific_anomalies = [100000, 100000, 100000, 500000, 500000, 900000, 599000, 595000, 590000, 580000, 570000, 150000, 250000, 350000, 450000]
        amounts = np.concatenate([amounts_normal, fake_amounts, specific_anomalies])
        dates = []
        for _ in range(len(amounts)):
            if np.random.rand() > 0.98: 
                dates.append(datetime(2026, 11, 1) + timedelta(days=np.random.randint(0, 30), hours=np.random.randint(0, 5)))
            else:
                dates.append(datetime(2026, 11, 1) + timedelta(days=np.random.randint(0, 30), hours=np.random.randint(9, 18)))
        df = pd.DataFrame({'amount': amounts, 'date': dates, 'counterparty': ['ООО Ромашка'] * len(amounts)})
        df.to_csv('test_transactions.csv', index=False)
        self.log(f"✅ Файл 'test_transactions.csv' создан! Записей: {len(df)}", "#00FF00")

    def load_file(self):
        options = QFileDialog.Options()
        filename, _ = QFileDialog.getOpenFileName(self, "Выбрать CSV файл", "", "CSV Files (*.csv)", options=options)
        if filename:
            try:
                self.df = pd.read_csv(filename)
                if 'date' in self.df.columns:
                    self.df['date'] = pd.to_datetime(self.df['date'])
                self.log(f"\n📂 Файл загружен: {filename.split('/')[-1]}", "#00FF00")
                self.log(f"Всего строк: {len(self.df)}")
                self.btn_run.setEnabled(True) 
                self.btn_sql.setEnabled(True)
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось прочитать файл:\n{e}")

    def run_audit(self):
        if self.df is None: return
        start_time = time.time()
        self.log_area.clear()
        self.log("=" * 65, "#00FF00")
        self.log(f"ЗАПУСК ПОЛНОГО АУДИТА (Pandas, База: {len(self.df)} записей)", "#00FF00")
        self.log("=" * 65, "#00FF00")

        duplicates = self.df[self.df.duplicated(subset=['amount'], keep=False)]
        if len(duplicates) > 0:
            self.log(f"\n1. Поиск дублей: найдено {len(duplicates)} записей.", "#FF5555")
            self.log(f"   ⚠️ ВНИМАНИЕ! Строки: {self.format_rows(duplicates)}", "#FF5555")
        
        self.log("\n2. Проверка по закону Бенфорда:", "#D4D4D4")
        first_digits = self.df['amount'].astype(str).str.replace('.', '', 1).str[0]
        first_digits = first_digits[first_digits.isin([str(i) for i in range(1, 10)])]
        actual_dist = first_digits.value_counts(normalize=True).sort_index() * 100
        benford_expected = {'1': 30.1, '2': 17.6, '3': 12.5, '4': 9.7, '5': 7.9, '6': 6.7, '7': 5.8, '8': 5.1, '9': 4.6}
        anomaly_found = False
        for digit, expected in benford_expected.items():
            actual = actual_dist.get(digit, 0.0)
            if abs(actual - expected) > 3.0:
                self.log(f"   ⚠️ Аномалия: цифра {digit} встречается в {actual:.1f}% (ожидалось {expected}%)", "#FF5555")
                anomaly_found = True
        if not anomaly_found: self.log("   ✅ Распределение цифр в норме.", "#00FF00")

        split_payments = self.df[(self.df['amount'] >= 550000) & (self.df['amount'] < 600000)]
        if len(split_payments) > 0:
            self.log(f"\n3. Дробление платежей (лимит 600к): найдено {len(split_payments)} записей.", "#FF5555")
            self.log(f"   ⚠️ Строки: {self.format_rows(split_payments)}", "#FF5555")

        round_amounts = self.df[(self.df['amount'] % 100000 == 0) & (self.df['amount'] >= 100000)]
        if len(round_amounts) > 0:
            self.log(f"\n4. Идеально круглые суммы: найдено {len(round_amounts)} записей.", "#FFAA00")

        if 'date' in self.df.columns:
            self.df['day_of_week'] = self.df['date'].dt.dayofweek
            self.df['hour'] = self.df['date'].dt.hour
            off_hours = self.df[((self.df['day_of_week'] >= 5) | (self.df['hour'] < 6)) & (self.df['amount'] > 50000)]
            if len(off_hours) > 0:
                self.log(f"\n5. Операции в выходные/ночью: найдено {len(off_hours)} записей.", "#FF5555")
                self.log(f"   ⚠️ Строки: {self.format_rows(off_hours)}", "#FF5555")

        end_time = time.time()
        self.log("\n" + "=" * 65, "#00FF00")
        self.log(f"ПРОВЕРКА PANDAS ЗАВЕРШЕНА ЗА {round(end_time - start_time, 3)} СЕК.", "#00FF00")

    def run_sql_audit(self):
        if self.df is None: return
        start_time = time.time()
        conn = sqlite3.connect(':memory:')
        cursor = conn.cursor()
        self.df.to_sql('transactions', conn, index=False)
        self.log_area.clear()
        self.log("=" * 65, "#00FF00")
        self.log("ЗАПУСК АУДИТА ЧЕРЕЗ SQL (SQLite)", "#00FF00")
        self.log("=" * 65, "#00FF00")

        sql_query_1 = "SELECT amount, COUNT(*) as count_ops FROM transactions GROUP BY amount HAVING count_ops > 1 LIMIT 5;"
        self.log("\n--- ЗАПРОС 1: Поиск дублей (GROUP BY + HAVING) ---", "#FFAA00")
        self.log(sql_query_1, "#888888")
        cursor.execute(sql_query_1)
        for row in cursor.fetchall():
            self.log(f"   ⚠️ Сумма {row[0]} встречается {row[1]} раз(а).", "#FF5555")

        sql_query_2 = "SELECT amount, date FROM transactions WHERE amount >= 900000 LIMIT 3;"
        self.log("\n--- ЗАПРОС 2: Крупные транзакции (WHERE) ---", "#FFAA00")
        self.log(sql_query_2, "#888888")
        cursor.execute(sql_query_2)
        for row in cursor.fetchall():
            self.log(f"   ℹ️ Сумма {row[0]} руб. Дата: {row[1][:10]}", "#FFAA00")
        conn.close()
        end_time = time.time()
        self.log("\n" + "=" * 65, "#00FF00")
        self.log(f"SQL-ПРОВЕРКА ЗАВЕРШЕНА ЗА {round(end_time - start_time, 3)} СЕК.", "#00FF00")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    ex = AuditApp()
    ex.show()
    sys.exit(app.exec_())