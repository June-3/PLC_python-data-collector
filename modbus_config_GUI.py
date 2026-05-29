import json
import os
import tkinter as tk
from tkinter import ttk, messagebox

CONFIG_FILE = "points_config.json"

DEFAULT_CONFIG = {
    "points": [
        {
            "name": "water_level",
            "address": 0,
            "register_type": "holding_register",
            "data_type": "uint16",
            "unit": "%",
            "slave": 1,
            "alarm_enabled": True,
            "alarm_threshold": 90,
            "alarm_direction": "above"
        },
        {
            "name": "temperature",
            "address": 1,
            "register_type": "holding_register",
            "data_type": "uint16",
            "unit": "°C",
            "slave": 1,
            "alarm_enabled": False,
            "alarm_threshold": None,
            "alarm_direction": "above"
        }
    ],
    "modbus_host": "127.0.0.1",
    "modbus_port": 502,
    "collect_interval": 5,
    "csv_filename": "plc_data.csv",
    "api_port": 5000
}

REGISTER_TYPES = ["holding_register", "input_register", "coil", "discrete_input"]
DATA_TYPES = ["uint16", "int16", "bool", "float32"]
ALARM_DIRECTIONS = ["above", "below"]


class PointsConfigGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("PLC Data Point Configuration")
        self.root.geometry("920x680")
        self.root.resizable(True, True)

        self.config = self._load_config()
        self.selected_index = None

        self._build_ui()
        self._refresh_point_list()
        self._populate_global_settings()

    def _load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    content = f.read().strip()
                    if content:
                        return json.loads(content)
            except (json.JSONDecodeError, Exception) as e:
                messagebox.showwarning("Config Load", f"Could not load config: {e}\nUsing defaults.")
        return json.loads(json.dumps(DEFAULT_CONFIG))

    def _save_config(self):
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(self.config, f, indent=2)
            messagebox.showinfo("Success", "Configuration saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save: {e}")

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self):
        self._build_point_list()
        self._build_action_buttons()
        self._build_edit_form()
        self._build_global_settings()
        self._build_save_button()

    def _build_point_list(self):
        frame = ttk.LabelFrame(self.root, text="Configured Data Points", padding=10)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 0))

        columns = ("name", "address", "register_type", "data_type", "unit", "slave")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        self.tree.heading("name", text="Name")
        self.tree.heading("address", text="Address")
        self.tree.heading("register_type", text="Register Type")
        self.tree.heading("data_type", text="Data Type")
        self.tree.heading("unit", text="Unit")
        self.tree.heading("slave", text="Slave")

        self.tree.column("name", width=140)
        self.tree.column("address", width=70)
        self.tree.column("register_type", width=140)
        self.tree.column("data_type", width=90)
        self.tree.column("unit", width=60)
        self.tree.column("slave", width=60)

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<<TreeviewSelect>>", self._on_point_select)

    def _build_action_buttons(self):
        frame = ttk.Frame(self.root)
        frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Button(frame, text="Add Point", command=self._on_add_point).pack(side=tk.LEFT, padx=3)
        ttk.Button(frame, text="Update Selected", command=self._on_update_point).pack(side=tk.LEFT, padx=3)
        ttk.Button(frame, text="Delete Selected", command=self._on_delete_point).pack(side=tk.LEFT, padx=3)
        ttk.Button(frame, text="Clear Form", command=self._on_clear_form).pack(side=tk.LEFT, padx=3)

    def _build_edit_form(self):
        frame = ttk.LabelFrame(self.root, text="Point Details", padding=10)
        frame.pack(fill=tk.X, padx=10, pady=5)

        # Row 0 — name, address, slave
        row0 = ttk.Frame(frame)
        row0.pack(fill=tk.X, pady=2)
        ttk.Label(row0, text="Name:").pack(side=tk.LEFT)
        self.var_name = tk.StringVar()
        ttk.Entry(row0, textvariable=self.var_name, width=20).pack(side=tk.LEFT, padx=(2, 20))

        ttk.Label(row0, text="Address:").pack(side=tk.LEFT)
        self.var_address = tk.StringVar(value="0")
        ttk.Entry(row0, textvariable=self.var_address, width=8).pack(side=tk.LEFT, padx=(2, 20))

        ttk.Label(row0, text="Slave ID:").pack(side=tk.LEFT)
        self.var_slave = tk.StringVar(value="1")
        ttk.Entry(row0, textvariable=self.var_slave, width=8).pack(side=tk.LEFT, padx=2)

        # Row 1 — register type, data type, unit
        row1 = ttk.Frame(frame)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="Register Type:").pack(side=tk.LEFT)
        self.var_register_type = tk.StringVar(value="holding_register")
        cb_reg = ttk.Combobox(row1, textvariable=self.var_register_type,
                              values=REGISTER_TYPES, state="readonly", width=18)
        cb_reg.pack(side=tk.LEFT, padx=(2, 20))

        ttk.Label(row1, text="Data Type:").pack(side=tk.LEFT)
        self.var_data_type = tk.StringVar(value="uint16")
        cb_dt = ttk.Combobox(row1, textvariable=self.var_data_type,
                             values=DATA_TYPES, state="readonly", width=10)
        cb_dt.pack(side=tk.LEFT, padx=(2, 20))

        ttk.Label(row1, text="Unit:").pack(side=tk.LEFT)
        self.var_unit = tk.StringVar()
        ttk.Entry(row1, textvariable=self.var_unit, width=10).pack(side=tk.LEFT, padx=2)

        # Row 2 — alarm
        row2 = ttk.Frame(frame)
        row2.pack(fill=tk.X, pady=2)
        self.var_alarm_enabled = tk.BooleanVar(value=False)
        ttk.Checkbutton(row2, text="Alarm Enabled", variable=self.var_alarm_enabled).pack(side=tk.LEFT, padx=3)

        ttk.Label(row2, text="Threshold:").pack(side=tk.LEFT, padx=(15, 2))
        self.var_alarm_threshold = tk.StringVar()
        ttk.Entry(row2, textvariable=self.var_alarm_threshold, width=10).pack(side=tk.LEFT, padx=2)

        ttk.Label(row2, text="Direction:").pack(side=tk.LEFT, padx=(15, 2))
        self.var_alarm_direction = tk.StringVar(value="above")
        cb_dir = ttk.Combobox(row2, textvariable=self.var_alarm_direction,
                              values=ALARM_DIRECTIONS, state="readonly", width=7)
        cb_dir.pack(side=tk.LEFT, padx=2)

    def _build_global_settings(self):
        frame = ttk.LabelFrame(self.root, text="Global Settings", padding=10)
        frame.pack(fill=tk.X, padx=10, pady=5)

        srow0 = ttk.Frame(frame)
        srow0.pack(fill=tk.X, pady=2)
        ttk.Label(srow0, text="Modbus Host:").pack(side=tk.LEFT)
        self.var_host = tk.StringVar()
        ttk.Entry(srow0, textvariable=self.var_host, width=18).pack(side=tk.LEFT, padx=(2, 20))

        ttk.Label(srow0, text="Port:").pack(side=tk.LEFT)
        self.var_port = tk.StringVar()
        ttk.Entry(srow0, textvariable=self.var_port, width=8).pack(side=tk.LEFT, padx=(2, 20))

        ttk.Label(srow0, text="Interval (s):").pack(side=tk.LEFT)
        self.var_interval = tk.StringVar()
        ttk.Entry(srow0, textvariable=self.var_interval, width=6).pack(side=tk.LEFT, padx=2)

        srow1 = ttk.Frame(frame)
        srow1.pack(fill=tk.X, pady=2)
        ttk.Label(srow1, text="CSV File:").pack(side=tk.LEFT)
        self.var_csv = tk.StringVar()
        ttk.Entry(srow1, textvariable=self.var_csv, width=25).pack(side=tk.LEFT, padx=(2, 20))

        ttk.Label(srow1, text="API Port:").pack(side=tk.LEFT)
        self.var_api_port = tk.StringVar()
        ttk.Entry(srow1, textvariable=self.var_api_port, width=8).pack(side=tk.LEFT, padx=2)

    def _build_save_button(self):
        frame = ttk.Frame(self.root)
        frame.pack(fill=tk.X, padx=10, pady=10)
        ttk.Button(frame, text="Save Configuration", command=self._on_save).pack(side=tk.RIGHT, padx=5)

    # ------------------------------------------------------------------
    # Point list helpers
    # ------------------------------------------------------------------
    def _refresh_point_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for i, pt in enumerate(self.config.get("points", [])):
            self.tree.insert("", tk.END, iid=str(i), values=(
                pt.get("name", ""),
                pt.get("address", 0),
                pt.get("register_type", "holding_register"),
                pt.get("data_type", "uint16"),
                pt.get("unit", ""),
                pt.get("slave", 1)
            ))

    def _populate_global_settings(self):
        self.var_host.set(self.config.get("modbus_host", "127.0.0.1"))
        self.var_port.set(str(self.config.get("modbus_port", 502)))
        self.var_interval.set(str(self.config.get("collect_interval", 5)))
        self.var_csv.set(self.config.get("csv_filename", "plc_data.csv"))
        self.var_api_port.set(str(self.config.get("api_port", 5000)))

    # ------------------------------------------------------------------
    # Form helpers
    # ------------------------------------------------------------------
    def _get_point_from_form(self):
        try:
            address = int(self.var_address.get())
        except ValueError:
            messagebox.showerror("Invalid Input", "Address must be an integer.")
            return None
        try:
            slave = int(self.var_slave.get())
        except ValueError:
            messagebox.showerror("Invalid Input", "Slave ID must be an integer.")
            return None

        alarm_enabled = self.var_alarm_enabled.get()
        alarm_threshold = None
        if alarm_enabled:
            raw = self.var_alarm_threshold.get().strip()
            if not raw:
                messagebox.showerror("Invalid Input", "Alarm threshold is required when alarm is enabled.")
                return None
            try:
                alarm_threshold = float(raw)
            except ValueError:
                messagebox.showerror("Invalid Input", "Alarm threshold must be a number.")
                return None

        return {
            "name": self.var_name.get().strip(),
            "address": address,
            "register_type": self.var_register_type.get(),
            "data_type": self.var_data_type.get(),
            "unit": self.var_unit.get().strip(),
            "slave": slave,
            "alarm_enabled": alarm_enabled,
            "alarm_threshold": alarm_threshold,
            "alarm_direction": self.var_alarm_direction.get()
        }

    def _set_form_from_point(self, pt):
        self.var_name.set(pt.get("name", ""))
        self.var_address.set(str(pt.get("address", 0)))
        self.var_register_type.set(pt.get("register_type", "holding_register"))
        self.var_data_type.set(pt.get("data_type", "uint16"))
        self.var_unit.set(pt.get("unit", ""))
        self.var_slave.set(str(pt.get("slave", 1)))
        self.var_alarm_enabled.set(pt.get("alarm_enabled", False))
        threshold = pt.get("alarm_threshold")
        self.var_alarm_threshold.set(str(threshold) if threshold is not None else "")
        self.var_alarm_direction.set(pt.get("alarm_direction", "above"))

    def _clear_form(self):
        self.var_name.set("")
        self.var_address.set("0")
        self.var_register_type.set("holding_register")
        self.var_data_type.set("uint16")
        self.var_unit.set("")
        self.var_slave.set("1")
        self.var_alarm_enabled.set(False)
        self.var_alarm_threshold.set("")
        self.var_alarm_direction.set("above")

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------
    def _on_point_select(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        self.selected_index = int(selection[0])
        pt = self.config["points"][self.selected_index]
        self._set_form_from_point(pt)

    def _on_add_point(self):
        pt = self._get_point_from_form()
        if pt is None:
            return
        if not pt["name"]:
            messagebox.showerror("Invalid Input", "Point name is required.")
            return
        self.config.setdefault("points", []).append(pt)
        self._refresh_point_list()
        self._clear_form()
        self.selected_index = None
        self.tree.selection_remove(self.tree.selection())

    def _on_update_point(self):
        if self.selected_index is None:
            messagebox.showwarning("No Selection", "Please select a point from the list first.")
            return
        pt = self._get_point_from_form()
        if pt is None:
            return
        if not pt["name"]:
            messagebox.showerror("Invalid Input", "Point name is required.")
            return
        self.config["points"][self.selected_index] = pt
        self._refresh_point_list()

    def _on_delete_point(self):
        if self.selected_index is None:
            messagebox.showwarning("No Selection", "Please select a point from the list first.")
            return
        if messagebox.askyesno("Confirm Delete", "Delete the selected point?"):
            del self.config["points"][self.selected_index]
            self.selected_index = None
            self._refresh_point_list()
            self._clear_form()
            self.tree.selection_remove(self.tree.selection())

    def _on_clear_form(self):
        self.selected_index = None
        self._clear_form()
        self.tree.selection_remove(self.tree.selection())

    def _on_save(self):
        host = self.var_host.get().strip()
        if not host:
            messagebox.showerror("Invalid Input", "Modbus Host is required.")
            return
        try:
            port = int(self.var_port.get())
        except ValueError:
            messagebox.showerror("Invalid Input", "Port must be an integer.")
            return
        try:
            interval = int(self.var_interval.get())
            if interval < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Input", "Interval must be a positive integer (seconds).")
            return
        csv_filename = self.var_csv.get().strip()
        if not csv_filename:
            messagebox.showerror("Invalid Input", "CSV filename is required.")
            return
        try:
            api_port = int(self.var_api_port.get())
        except ValueError:
            messagebox.showerror("Invalid Input", "API Port must be an integer.")
            return

        self.config["modbus_host"] = host
        self.config["modbus_port"] = port
        self.config["collect_interval"] = interval
        self.config["csv_filename"] = csv_filename
        self.config["api_port"] = api_port

        if not self.config.get("points"):
            messagebox.showwarning("No Points", "No data points configured. Add at least one point before saving.")
            return

        self._save_config()


if __name__ == "__main__":
    root = tk.Tk()
    app = PointsConfigGUI(root)
    root.mainloop()
