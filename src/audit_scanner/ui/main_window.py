import time
import pandas as pd
from pathlib import Path
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QTextEdit, QFileDialog, QMessageBox, QLabel, QFrame)
from PySide6.QtGui import QFont

from ..core import audit_engine
from ..data.generator import generate_transactions

class AuditApp(QWidget):
    def __init__(self):
        super().__init__()
        self.df = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Data Audit Scanner')
        self.resize(1000, 800)
        
        style_path = Path(__file__).parent.parent.parent / "resources" / "style.qss"
        if style_path.exists():
            with open(style_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())

        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(25, 25, 25, 25)

        header_frame = QFrame()
        header_frame.setObjectName("header_frame")
        header_layout = QHBoxLayout(header_frame)
        
        logo = QLabel("✔")
        logo.setStyleSheet("color: #21A038; font-size: 40px; font-weight: bold;")
        header_layout.addWidget(logo)
        
        text_layout = QVBoxLayout()
        title = QLabel('Аудит-Сканер транзакций')
        title.setFont(QFont('Segoe UI', 20, QFont.Weight.Bold)) 
        title.setStyleSheet("color: #1E1E1E; background-color: transparent;") # Темный текст, прозрачный фон
        text_layout.addWidget(title)
        
        subtitle = QLabel('Инструмент цифрового аудита (Python + SQL)')
        subtitle.setStyleSheet("color: #555555; background-color: transparent;")
        text_layout.addWidget(subtitle)
        
        header_layout.addLayout(text_layout)
        header_layout.addStretch()
        layout.addWidget(header_frame)

        # --- ПАНЕЛЬ КНОПОК ---
        btn_layout = QHBoxLayout()
        
        self.btn_gen = QPushButton('1. Сгенерировать 10 000 транзакций')
        self.btn_gen.clicked.connect(self.generate_data)
        btn_layout.addWidget(self.btn_gen)

        self.btn_load = QPushButton('2. Загрузить CSV')
        self.btn_load.clicked.connect(self.load_file)
        btn_layout.addWidget(self.btn_load)

        self.btn_run = QPushButton('3. АУДИТ (Pandas)')
        self.btn_run.clicked.connect(self.run_audit)
        self.btn_run.setEnabled(False) 
        btn_layout.addWidget(self.btn_run)

        # ВОЗВРАЩАЕМ КНОПКУ SQL
        self.btn_sql = QPushButton('4. АУДИТ (SQL)')
        self.btn_sql.clicked.connect(self.run_sql_audit)
        self.btn_sql.setEnabled(False) 
        btn_layout.addWidget(self.btn_sql)

        layout.addLayout(btn_layout)

        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        layout.addWidget(self.log_area)

        self.setLayout(layout)
        self.log("Система готова к работе. Загрузите файл.", "#00FF00")

    def log(self, message, color="#D4D4D4"):
        self.log_area.append(f'<span style="color:{color};">{message}</span>')

    def generate_data(self):
        self.log("\nГенерация 10 000 транзакций...", "#00FF00")
        df = generate_transactions(10000)
        df.to_csv('test_transactions.csv', index=False)
        self.log(f"✅ Файл 'test_transactions.csv' создан! Записей: {len(df)}", "#00FF00")

    def load_file(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Выбрать CSV", "", "CSV Files (*.csv)")
        if filename:
            try:
                self.df = pd.read_csv(filename)
                if 'date' in self.df.columns:
                    self.df['date'] = pd.to_datetime(self.df['date'])
                self.log(f"\n📂 Файл загружен: {filename}", "#00FF00")
                self.log(f"Всего строк: {len(self.df)}")
                self.btn_run.setEnabled(True) 
                self.btn_sql.setEnabled(True) # Активируем и кнопку SQL
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка чтения:\n{e}")

    def format_rows(self, df_subset):
        """Форматирует номера строк для красивого вывода."""
        rows = [str(i + 1) for i in df_subset.index[:5]]
        rows_str = ", ".join(rows)
        if len(df_subset) > 5:
            rows_str += f" ... (и еще {len(df_subset) - 5} строк)"
        return rows_str

    def run_audit(self):
        if self.df is None: return
        start_time = time.time()
        self.log_area.clear()
        self.log("=" * 60, "#00FF00")
        self.log(f"ЗАПУСК АУДИТА PANDAS (База: {len(self.df)} записей)", "#00FF00")
        self.log("=" * 60, "#00FF00")

        # 1. Дубли
        dups = audit_engine.find_duplicates(self.df)
        if len(dups) > 0:
            rows_str = self.format_rows(dups)
            self.log(f"⚠️ Найдено дублей: {len(dups)}", "#FF5555")
            self.log(f"   Строки: {rows_str}", "#FF5555")
        else:
            self.log("✅ Дублей не найдено.", "#00FF00")
        
        # 2. Бенфорд
        self.log("\nПроверка по закону Бенфорда:", "#D4D4D4")
        benford_anomalies = audit_engine.check_benford(self.df)
        if benford_anomalies:
            for a in benford_anomalies:
                self.log(f"  ⚠️ Цифра {a['digit']}: {a['actual']:.1f}% (ожидалось {a['expected']}%)", "#FF5555")
        else:
            self.log("  ✅ Аномалий нет", "#00FF00")

        # 3. Дробление
        splits = audit_engine.find_split_payments(self.df)
        if len(splits) > 0:
            rows_str = self.format_rows(splits)
            self.log(f"\n⚠️ Дробление лимита: {len(splits)} записей", "#FF5555")
            self.log(f"   Строки: {rows_str}", "#FF5555")
        else:
            self.log("\n✅ Дробления лимита не найдено.", "#00FF00")

        # 4. Круглые суммы
        rounds = audit_engine.find_round_amounts(self.df)
        if len(rounds) > 0:
            rows_str = self.format_rows(rounds)
            self.log(f"\nℹ️ Круглых сумм: {len(rounds)}", "#FFAA00")
            self.log(f"   Строки: {rows_str}", "#FFAA00")
        else:
            self.log("\n✅ Идеально круглых сумм не найдено.", "#00FF00")

        # 5. Ночные операции
        nights = audit_engine.find_off_hours(self.df)
        if len(nights) > 0:
            rows_str = self.format_rows(nights)
            self.log(f"\n⚠️ Ночных операций: {len(nights)}", "#FF5555")
            self.log(f"   Строки: {rows_str}", "#FF5555")
        else:
            self.log("\n✅ Ночных операций не найдено.", "#00FF00")

        # Закрывающая линия
        self.log("\n" + "=" * 60, "#00FF00")
        self.log(f"PANDAS АУДИТ ЗАВЕРШЕН ЗА {round(time.time() - start_time, 3)} СЕК.", "#00FF00")
        self.log("=" * 60, "#00FF00")

    def run_sql_audit(self):
        if self.df is None: return
        start_time = time.time()
        self.log_area.clear()
        self.log("=" * 60, "#00FF00")
        self.log("ЗАПУСК АУДИТА SQL (SQLite)", "#00FF00")
        self.log("=" * 60, "#00FF00")

        # Вызываем функцию из нашего ядра
        results = audit_engine.run_sql_audit(self.df)

        self.log("\n--- ЗАПРОС 1: Поиск дублей (GROUP BY + HAVING) ---", "#FFAA00")
        self.log(results["query_1"], "#888888")
        if results["duplicates"]:
            for row in results["duplicates"]:
                self.log(f"   ⚠️ Сумма {row[0]} встречается {row[1]} раз(а).", "#FF5555")
        else:
            self.log("   ✅ Дублей не найдено.", "#00FF00")

        self.log("\n--- ЗАПРОС 2: Крупные транзакции (WHERE) ---", "#FFAA00")
        self.log(results["query_2"], "#888888")
        if results["large_tx"]:
            for row in results["large_tx"]:
                self.log(f"   ℹ️ Сумма {row[0]} руб. Дата: {row[1][:10]}", "#FFAA00")

        self.log("\n" + "=" * 60, "#00FF00")
        self.log(f"SQL АУДИТ ЗАВЕРШЕН ЗА {round(time.time() - start_time, 3)} СЕК.", "#00FF00")
        self.log("=" * 60, "#00FF00")