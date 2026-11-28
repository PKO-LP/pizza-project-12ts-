"""
PizzaOrder — приложение для учёта заказов доставки пиццы.
Проект: MyPizza. Автор: Кульков Платон, группа 12 ТЭС.
Версия: v1.0 (03.01.2027)
Стек: Python 3.10+, Tkinter (стандартная библиотека).

ВАЖНО: файл должен называться main.py, а НЕ site.py —
иначе он затеняет стандартный модуль Python site.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import re

# ---------------------------------------------------------------
# Глобальные данные и константы
# ---------------------------------------------------------------
ORDERS = []  # список словарей Python в памяти

STATUSES = ["Принят", "Готовится", "В доставке", "Доставлен"]

# Разрешённые переходы: только вперёд по цепочке, из последнего — никуда
STATUS_FLOW = {s: STATUSES[i + 1] if i + 1 < len(STATUSES) else None
               for i, s in enumerate(STATUSES)}


# ---------------------------------------------------------------
# Приложение
# ---------------------------------------------------------------
class PizzaOrderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("PizzaOrder — учёт заказов доставки пиццы")
        self.root.geometry("1150x720")
        self.root.minsize(1000, 600)

        self.selected_order_id = None
        self.entries = {}
        self.status_var = tk.StringVar(value=STATUSES[0])
        self.search_var = tk.StringVar()
        self.filter_var = tk.StringVar(value="Все")

        self._build_form()
        self._build_search()
        self._build_table()
        self._build_status_bar()

        # Автоматический поиск по мере ввода.
        # В Python 3.13 старый .trace() удалён — используем .trace_add().
        self.search_var.trace_add(
            "write", lambda *args: self.refresh_table()
        )

    # -----------------------------------------------------------
    # Построение интерфейса
    # -----------------------------------------------------------
    def _build_form(self):
        form = ttk.LabelFrame(self.root, text="Данные заказа", padding=10)
        form.pack(fill="x", padx=10, pady=5)

        fields = [
            ("order_id", "Номер заказа:", 0, 0),
            ("datetime", "Дата и время (ДД.ММ.ГГГГ ЧЧ:ММ):", 0, 1),
            ("client_name", "Имя клиента:", 0, 2),
            ("phone", "Телефон:", 1, 0),
            ("address", "Адрес доставки:", 1, 1),
            ("items", "Состав заказа:", 1, 2),
            ("total", "Сумма:", 2, 0),
        ]
        for key, label, row, col in fields:
            ttk.Label(form, text=label).grid(
                row=row, column=col * 2, sticky="e", padx=4, pady=4
            )
            entry = ttk.Entry(form, width=30)
            entry.grid(row=row, column=col * 2 + 1, sticky="we", padx=4, pady=4)
            self.entries[key] = entry

        ttk.Label(form, text="Статус:").grid(
            row=2, column=2, sticky="e", padx=4, pady=4
        )
        self.status_combo = ttk.Combobox(
            form, textvariable=self.status_var,
            values=STATUSES, state="readonly", width=27
        )
        self.status_combo.grid(row=2, column=3, sticky="we", padx=4, pady=4)

        btn_frame = ttk.Frame(form)
        btn_frame.grid(row=2, column=4, columnspan=2, padx=4, pady=4, sticky="e")
        ttk.Button(btn_frame, text="Добавить",
                   command=self.add_order).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Сохранить изменения",
                   command=self.save_changes).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Удалить",
                   command=self.delete_order).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Очистить форму",
                   command=self.clear_form).pack(side="left", padx=2)

        for i in range(6):
            form.columnconfigure(i, weight=1 if i % 2 == 1 else 0)

    def _build_search(self):
        frame = ttk.LabelFrame(self.root, text="Поиск и фильтр", padding=10)
        frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame, text="Поиск (номер или телефон):").pack(side="left", padx=4)
        ttk.Entry(frame, textvariable=self.search_var, width=30).pack(
            side="left", padx=4
        )

        ttk.Label(frame, text="Статус:").pack(side="left", padx=(20, 4))
        filter_combo = ttk.Combobox(
            frame, textvariable=self.filter_var,
            values=["Все"] + STATUSES, state="readonly", width=15
        )
        filter_combo.pack(side="left", padx=4)
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_table())

    def _build_table(self):
        frame = ttk.Frame(self.root)
        frame.pack(fill="both", expand=True, padx=10, pady=5)

        columns = ("order_id", "datetime", "client_name", "phone",
                   "address", "items", "total", "status")
        headers = {
            "order_id": "№", "datetime": "Дата и время",
            "client_name": "Клиент", "phone": "Телефон",
            "address": "Адрес", "items": "Состав",
            "total": "Сумма", "status": "Статус",
        }

        self.tree = ttk.Treeview(frame, columns=columns, show="headings", height=15)
        for col in columns:
            self.tree.heading(col, text=headers[col])
            if col == "order_id":
                width, anchor = 55, "center"
            elif col == "total":
                width, anchor = 90, "e"
            elif col == "status":
                width, anchor = 110, "center"
            else:
                width, anchor = 150, "w"
            self.tree.column(col, width=width, anchor=anchor)

        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def _build_status_bar(self):
        self.status_label = ttk.Label(self.root, text="Заказов: 0", anchor="w")
        self.status_label.pack(fill="x", padx=12, pady=(0, 6))

    # -----------------------------------------------------------
    # Валидация
    # -----------------------------------------------------------
    def _validate(self, data: dict, is_edit: bool = False):
        # 1. Обязательные поля
        required = [
            ("order_id", "номер заказа"),
            ("datetime", "дата и время"),
            ("client_name", "имя клиента"),
            ("phone", "телефон"),
            ("address", "адрес"),
            ("items", "состав заказа"),
            ("total", "сумма"),
        ]
        for key, name in required:
            if not data[key].strip():
                messagebox.showerror(
                    "Ошибка", f"Заполните обязательное поле: {name}"
                )
                return None

        # 2. Номер заказа — целое положительное, уникальное
        try:
            oid = int(data["order_id"])
            if oid <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Ошибка", "Номер заказа должен быть целым положительным числом"
            )
            return None

        for o in ORDERS:
            if o["order_id"] == oid and (not is_edit or oid != self.selected_order_id):
                messagebox.showerror(
                    "Ошибка", "Заказ с таким номером уже существует"
                )
                return None

        # 3. Дата и время
        try:
            datetime.strptime(data["datetime"].strip(), "%d.%m.%Y %H:%M")
        except ValueError:
            messagebox.showerror(
                "Ошибка",
                "Дата и время должны быть в формате ДД.ММ.ГГГГ ЧЧ:ММ"
            )
            return None

        # 4. Телефон — 10–11 цифр
        if not re.fullmatch(r"\d{10,11}", data["phone"].strip()):
            messagebox.showerror(
                "Ошибка", "Телефон должен содержать 10–11 цифр"
            )
            return None

        # 5. Сумма — положительное число
        try:
            total = float(data["total"].replace(",", "."))
            if total <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Ошибка", "Сумма должна быть положительным числом"
            )
            return None

        return {
            "order_id": oid,
            "datetime": data["datetime"].strip(),
            "client_name": data["client_name"].strip(),
            "phone": data["phone"].strip(),
            "address": data["address"].strip(),
            "items": data["items"].strip(),
            "total": round(total, 2),
            "status": data["status"],
        }

    def _collect_form(self) -> dict:
        data = {key: entry.get() for key, entry in self.entries.items()}
        data["status"] = self.status_var.get()
        return data

    # -----------------------------------------------------------
    # Действия пользователя
    # -----------------------------------------------------------
    def add_order(self):
        data = self._validate(self._collect_form())
        if data is None:
            return
        ORDERS.append(data)
        # Сбрасываем поиск и фильтр, чтобы новый заказ был виден
        self.search_var.set("")
        self.filter_var.set("Все")
        self.selected_order_id = None
        self.clear_form()
        self.refresh_table()
        messagebox.showinfo("Успех", f"Заказ № {data['order_id']} добавлен")

    def save_changes(self):
        if self.selected_order_id is None:
            messagebox.showwarning("Внимание", "Выберите заказ в таблице")
            return

        old_status = next(
            (o["status"] for o in ORDERS if o["order_id"] == self.selected_order_id),
            None,
        )
        data = self._validate(self._collect_form(), is_edit=True)
        if data is None:
            return

        # Проверка перехода статуса
        if old_status != data["status"]:
            allowed = STATUS_FLOW.get(old_status)
            if data["status"] != allowed:
                messagebox.showerror(
                    "Ошибка",
                    f"Недопустимый переход статуса: «{old_status}» → «{data['status']}». "
                    f"Разрешён только переход в «{allowed}»."
                    if allowed else
                    f"Из статуса «{old_status}» переходы запрещены."
                )
                return

        for i, o in enumerate(ORDERS):
            if o["order_id"] == self.selected_order_id:
                ORDERS[i] = data
                break

        self.refresh_table()
        messagebox.showinfo("Успех", "Изменения сохранены")

    def delete_order(self):
        if self.selected_order_id is None:
            messagebox.showwarning("Внимание", "Выберите заказ в таблице")
            return
        if not messagebox.askyesno(
            "Подтверждение",
            f"Удалить заказ № {self.selected_order_id}?"
        ):
            return
        ORDERS[:] = [o for o in ORDERS if o["order_id"] != self.selected_order_id]
        self.clear_form()
        self.refresh_table()

    def clear_form(self):
        for entry in self.entries.values():
            entry.delete(0, "end")
        self.status_var.set(STATUSES[0])
        self.selected_order_id = None
        for item in self.tree.selection():
            self.tree.selection_remove(item)

    # -----------------------------------------------------------
    # Таблица
    # -----------------------------------------------------------
    def refresh_table(self):
        # Защита на случай вызова до построения таблицы
        if not hasattr(self, "tree"):
            return

        prev_sel = self.selected_order_id

        for row in self.tree.get_children():
            self.tree.delete(row)

        query = self.search_var.get().strip()
        status_filter = self.filter_var.get()

        shown = 0
        for o in ORDERS:
            if query and query not in str(o["order_id"]) and query not in o["phone"]:
                continue
            if status_filter != "Все" and o["status"] != status_filter:
                continue
            self.tree.insert(
                "", "end", iid=str(o["order_id"]),
                values=(
                    o["order_id"], o["datetime"], o["client_name"], o["phone"],
                    o["address"], o["items"], f"{o['total']:.2f}", o["status"],
                ),
            )
            shown += 1

        # Сохраняем выделение, если заказ всё ещё в таблице
        if prev_sel is not None:
            try:
                self.tree.selection_set(str(prev_sel))
            except tk.TclError:
                pass

        if query and shown == 0:
            self.status_label.config(text="Заказы не найдены")
        else:
            self.status_label.config(text=f"Показано: {shown} из {len(ORDERS)}")

    def on_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        oid = int(selection[0])
        for o in ORDERS:
            if o["order_id"] == oid:
                self.selected_order_id = oid
                for key in ("order_id", "datetime", "client_name",
                            "phone", "address", "items", "total"):
                    self.entries[key].delete(0, "end")
                    self.entries[key].insert(0, str(o[key]))
                self.entries["total"].delete(0, "end")
                self.entries["total"].insert(0, f"{o['total']:.2f}")
                self.status_var.set(o["status"])
                break


# ---------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------
def main():
    root = tk.Tk()
    PizzaOrderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()