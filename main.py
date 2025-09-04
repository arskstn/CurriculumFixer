import sys
import os
import re
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton,
    QFileDialog, QCheckBox, QScrollArea, QMessageBox
)
from PyQt6.QtCore import Qt
from icalendar import Calendar

CONFIG_FILE = "filter_config.txt"


def clean_subject_name(raw_name: str) -> str:
    """
    Убирает пометки вида (ЛК), (ЛБ), (ПР) из названия предмета.
    Убрать, если требуется гибкая настройка позднее
    """
    return re.sub(r"\s*\((ЛК|ЛБ|ПР)\)\s*", "", raw_name).strip()


class ScheduleFilterApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Фильтр расписания (.ics)")
        self.resize(500, 600)

        main_layout = QVBoxLayout(self)
        self.button_import = QPushButton("Импортировать .ics")
        self.button_import.clicked.connect(self.load_calendar_file)
        main_layout.addWidget(self.button_import)
        self.button_restore = QPushButton("Восстановить прошлый фильтр")
        self.button_restore.clicked.connect(self.restore_filter_from_file)
        main_layout.addWidget(self.button_restore)


        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_area.setWidget(self.scroll_content)
        main_layout.addWidget(self.scroll_area)
        self.button_export = QPushButton("Экспортировать .ics")
        self.button_export.clicked.connect(self.export_filtered_calendar)
        main_layout.addWidget(self.button_export)

        self.subject_checkboxes: dict[str, QCheckBox] = {}
        self.subject_events: dict[str, list] = {}
        self.all_events = []

    def load_calendar_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите .ics файл", "", "iCalendar Files (*.ics)"
        )
        if not file_path:
            return

        with open(file_path, "rb") as f:
            calendar = Calendar.from_ical(f.read())

        self.subject_checkboxes.clear()
        self.subject_events.clear()
        self.all_events.clear()
        self._clear_scroll_area()

        for event in calendar.walk("VEVENT"):
            summary = str(event.get("SUMMARY"))
            subject = clean_subject_name(summary)

            if subject not in self.subject_events:
                self.subject_events[subject] = []
            self.subject_events[subject].append(event)
            self.all_events.append(event)

        for subject in sorted(self.subject_events.keys(), key=lambda s: s.lower()):
            checkbox = QCheckBox(subject)
            checkbox.setChecked(True)
            self.scroll_layout.addWidget(checkbox)
            self.subject_checkboxes[subject] = checkbox

        QMessageBox.information(self, "Файл загружен", "Выберите предметы для сохранения.")

    def export_filtered_calendar(self):
        if not self.all_events:
            QMessageBox.warning(self, "Ошибка", "Сначала импортируйте файл!")
            return

        new_calendar = Calendar()
        new_calendar.add("prodid", "-//Schedule Filtered Calendar//")
        new_calendar.add("version", "2.0")

        enabled_subjects = []
        for subject, checkbox in self.subject_checkboxes.items():
            if checkbox.isChecked():
                enabled_subjects.append(subject)
                for event in self.subject_events[subject]:
                    new_calendar.add_component(event)

        self._save_filter_config(enabled_subjects)

        save_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить .ics", "filtered.ics", "iCalendar Files (*.ics)"
        )
        if not save_path:
            return

        with open(save_path, "wb") as f:
            f.write(new_calendar.to_ical())

        QMessageBox.information(self, "Успех", "Файл сохранён!")

    def restore_filter_from_file(self):
        if not os.path.exists(CONFIG_FILE):
            QMessageBox.warning(self, "Ошибка", "Файл конфигурации не найден.")
            return

        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            saved_subjects = [line.strip() for line in f if line.strip()]

        for subject, checkbox in self.subject_checkboxes.items():
            checkbox.setChecked(subject in saved_subjects)

        QMessageBox.information(self, "Фильтр восстановлен",
                                f"Загружено {len(saved_subjects)} сохранённых предметов.")


    def _clear_scroll_area(self):
        while self.scroll_layout.count():
            item = self.scroll_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _save_filter_config(self, subjects: list[str]):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(subjects))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ScheduleFilterApp()
    window.show()
    sys.exit(app.exec())