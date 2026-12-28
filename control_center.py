#!/usr/bin/env python3
"""Aspectehitus Control Center — локальная панель управления проектом."""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import shlex

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / ".venv" / "bin" / "python"
LLAMA_SERVER = Path.home() / "AI" / "llama.cpp" / "build" / "bin" / "llama-server"
MODEL = Path.home() / "AI" / "models" / "Qwen3.5-4B-Q4_K_M.gguf"
RESULTS = ROOT / "results"
CONFIG = ROOT / "config"
LOGS = ROOT / "logs"
MASTER_SPEC = CONFIG / "PROJECT_MASTER_SPEC.md"
SERVER_URL = "http://127.0.0.1:9931/health"
SERVER_LOG = LOGS / "llama-server-control-center.log"
SERVER_PID_FILE = LOGS / "control-center-server.pid"
APP_LOG = LOGS / "control-center.log"
TERMINAL_HELPER = ROOT / "agents" / "terminal_pty.py"


def server_is_healthy(timeout: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(SERVER_URL, timeout=timeout) as response:
            if response.status != 200:
                return False
            payload = json.loads(response.read().decode("utf-8"))
            return payload.get("status") == "ok"
    except (OSError, ValueError, urllib.error.URLError):
        return False


def find_project_server_pids() -> list[int]:
    """Find only llama-server processes matching this model and port."""
    try:
        output = subprocess.check_output(
            ["ps", "-axo", "pid=,command="],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        return []

    found: list[int] = []
    expected_model = str(MODEL)
    expected_binary = str(LLAMA_SERVER)

    for line in output.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) != 2:
            continue
        try:
            pid = int(parts[0])
        except ValueError:
            continue
        command = parts[1]
        binary_match = (
            expected_binary in command
            or "./build/bin/llama-server" in command
        )
        model_match = expected_model in command
        port_match = re.search(r"(?:^|\s)--port\s+9931(?:\s|$)", command)
        if binary_match and model_match and port_match:
            found.append(pid)
    return found


class ControlCenter:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Aspectehitus Control Center")
        self.root.geometry("1180x900")
        self.root.minsize(980, 700)

        self.task_process: subprocess.Popen[str] | None = None
        self.task_thread: threading.Thread | None = None
        self.server_thread: threading.Thread | None = None
        self.busy = False
        self.log_lock = threading.Lock()
        self.terminal_process = None
        self.terminal_reader_thread = None
        self.terminal_write_lock = threading.Lock()
        self.terminal_history = []
        self.terminal_history_pos = 0
        self.terminal_capture_counter = 0
        self.current_terminal_capture_id = 0
        self.last_terminal_answer_counter = 0
        self.terminal_prompt_marker = "\x1eAE_PROMPT_BOUNDARY\x1f"
        self.terminal_marker_pending = ""
        self.terminal_capture_active = False
        self.terminal_capture_command = ""
        self.terminal_capture_text = ""
        self.last_terminal_answer = ""
        self.server_log_offset = 0

        self.server_monitor_busy = False
        self.detached_tabs = {}
        self._setup_style()
        self._build_ui()
        self._load_server_log_initial()
        self.start_terminal()
        self.root.after(500, self._poll_server_log)
        self.refresh_status()
        self.root.after(5000, self._periodic_status)
        self.root.after(1200, self._poll_server_monitor)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.log("Панель управления запущена.")
        self.log(f"Папка проекта: {ROOT}")
        self.log("AI-сервер продолжает работать независимо от открытого окна панели.")

    def _setup_style(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("App.TFrame", background="#f2f3f5")
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("Title.TLabel", background="#f2f3f5", foreground="#20252b", font=("Helvetica Neue", 22, "bold"))
        style.configure("Sub.TLabel", background="#f2f3f5", foreground="#59636e", font=("Helvetica Neue", 10))
        style.configure("CardTitle.TLabel", background="#ffffff", foreground="#252a30", font=("Helvetica Neue", 13, "bold"))
        style.configure("Body.TLabel", background="#ffffff", foreground="#424b55", font=("Helvetica Neue", 10))
        style.configure("Status.TLabel", background="#ffffff", foreground="#3b4650", font=("Helvetica Neue", 11, "bold"))
        style.configure("Accent.TButton", font=("Helvetica Neue", 10, "bold"), padding=(12, 9))
        style.configure("TButton", font=("Helvetica Neue", 10), padding=(10, 8))

    def _build_ui(self) -> None:
        self.root.title("Aspectehitus Control Center")
        self.root.geometry("1320x920")
        self.root.minsize(1050, 740)

        outer = ttk.Frame(
            self.root,
            style="App.TFrame",
            padding=14,
        )
        outer.pack(fill="both", expand=True)

        # Верхняя панель
        header = ttk.Frame(outer, style="App.TFrame")
        header.pack(fill="x", pady=(0, 12))

        ttk.Label(
            header,
            text="ASPECTEHITUS",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Label(
            header,
            text="CONTROL CENTER 2.0  ·  Локальная AI-среда",
            style="Sub.TLabel",
        ).pack(side="left", padx=18)

        # Постоянный индикатор сервера
        status_bar = ttk.Frame(
            outer,
            style="Card.TFrame",
            padding=9,
        )
        status_bar.pack(fill="x", pady=(0, 12))

        self.server_status = tk.StringVar(
            value="Проверка AI Server..."
        )

        self.server_dot = tk.Label(
            status_bar,
            text="●",
            bg="#ffffff",
            fg="#9aa3ad",
            font=("Helvetica Neue", 14),
        )
        self.server_dot.pack(side="left", padx=(3, 8))

        ttk.Label(
            status_bar,
            textvariable=self.server_status,
            style="Status.TLabel",
        ).pack(side="left")

        ttk.Label(
            status_bar,
            text="Qwen 3.5 4B  ·  127.0.0.1:9931",
            style="Body.TLabel",
        ).pack(side="right", padx=8)

        # Рабочие вкладки
        detach_toolbar = ttk.Frame(outer, style="App.TFrame")
        detach_toolbar.pack(fill="x", pady=(0, 8))

        ttk.Button(
            detach_toolbar,
            text="↙ Вернуть отдельные вкладки",
            command=self._reattach_all_tabs,
        ).pack(side="right", padx=(8, 0))

        ttk.Button(
            detach_toolbar,
            text="↗ Отделить активную вкладку",
            command=self._detach_current_tab,
        ).pack(side="right")
        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both", expand=True)

        self.overview_tab_shell = tk.Frame(
            self.notebook,
            bg="#f2f3f5",
            bd=0,
            highlightthickness=0,
        )
        self.overview_tab = ttk.Frame(
            self.overview_tab_shell,
            style="App.TFrame",
            padding=16,
        )
        self.overview_tab.pack(fill='both', expand=True)
        self.server_tab_shell = tk.Frame(
            self.notebook,
            bg="#f2f3f5",
            bd=0,
            highlightthickness=0,
        )
        self.server_tab = ttk.Frame(
            self.server_tab_shell,
            style="App.TFrame",
            padding=12,
        )
        self.server_tab.pack(fill='both', expand=True)
        self.terminal_tab_shell = tk.Frame(
            self.notebook,
            bg="#f2f3f5",
            bd=0,
            highlightthickness=0,
        )
        self.terminal_tab = ttk.Frame(
            self.terminal_tab_shell,
            style="App.TFrame",
            padding=12,
        )
        self.terminal_tab.pack(fill='both', expand=True)
        self.agents_tab_shell = tk.Frame(
            self.notebook,
            bg="#f2f3f5",
            bd=0,
            highlightthickness=0,
        )
        self.agents_tab = ttk.Frame(
            self.agents_tab_shell,
            style="App.TFrame",
            padding=16,
        )
        self.agents_tab.pack(fill='both', expand=True)
        self.spec_tab_shell = tk.Frame(
            self.notebook,
            bg="#f2f3f5",
            bd=0,
            highlightthickness=0,
        )
        self.spec_tab = ttk.Frame(
            self.spec_tab_shell,
            style="App.TFrame",
            padding=16,
        )
        self.spec_tab.pack(fill='both', expand=True)
        self.stages_tab_shell = tk.Frame(
            self.notebook,
            bg="#f2f3f5",
            bd=0,
            highlightthickness=0,
        )
        self.stages_tab = ttk.Frame(
            self.stages_tab_shell,
            style="App.TFrame",
            padding=16,
        )
        self.stages_tab.pack(fill='both', expand=True)
        self.results_tab_shell = tk.Frame(
            self.notebook,
            bg="#f2f3f5",
            bd=0,
            highlightthickness=0,
        )
        self.results_tab = ttk.Frame(
            self.results_tab_shell,
            style="App.TFrame",
            padding=12,
        )
        self.results_tab.pack(fill='both', expand=True)
        self.journal_tab_shell = tk.Frame(
            self.notebook,
            bg="#f2f3f5",
            bd=0,
            highlightthickness=0,
        )
        self.journal_tab = ttk.Frame(
            self.journal_tab_shell,
            style="App.TFrame",
            padding=12,
        )
        self.journal_tab.pack(fill='both', expand=True)

        tabs = [
            (self.overview_tab_shell, "Обзор"),
            (self.server_tab_shell, "AI Server"),
            (self.terminal_tab_shell, "Terminal"),
            (self.agents_tab_shell, "AI Agents"),
            (self.spec_tab_shell, "Master Spec"),
            (self.stages_tab_shell, "Этапы"),
            (self.results_tab_shell, "Результаты"),
            (self.journal_tab_shell, "Журнал"),
        ]

        for frame, title in tabs:
            self.notebook.add(frame, text=title)

        # ============================================
        # ОБЗОР
        # ============================================

        overview = ttk.Frame(
            self.overview_tab,
            style="App.TFrame",
        )
        overview.pack(fill="both", expand=True)

        ttk.Label(
            overview,
            text="Рабочее пространство",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 15))

        grid = ttk.Frame(
            overview,
            style="App.TFrame",
        )
        grid.pack(fill="both", expand=True)

        for column in range(2):
            grid.columnconfigure(column, weight=1)

        for row in range(2):
            grid.rowconfigure(row, weight=1)

        # Карточка сервера
        server_card = ttk.Frame(
            grid,
            style="Card.TFrame",
            padding=18,
        )
        server_card.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 7),
            pady=(0, 7),
        )

        ttk.Label(
            server_card,
            text="AI SERVER",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        ttk.Label(
            server_card,
            text="Qwen 3.5 4B · Port 9931",
            style="Body.TLabel",
        ).pack(anchor="w", pady=3)

        ttk.Button(
            server_card,
            text="Открыть AI Server",
            command=lambda: self.notebook.select(self.server_tab),
        ).pack(fill="x", pady=(12, 4))

        server_buttons = ttk.Frame(
            server_card,
            style="Card.TFrame",
        )
        server_buttons.pack(fill="x")

        ttk.Button(
            server_buttons,
            text="Запустить",
            command=self.start_server,
        ).pack(side="left", padx=(0, 5))

        ttk.Button(
            server_buttons,
            text="Остановить",
            command=self.stop_server,
        ).pack(side="left", padx=5)

        # Карточка проекта
        project_card = ttk.Frame(
            grid,
            style="Card.TFrame",
            padding=18,
        )
        project_card.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(7, 0),
            pady=(0, 7),
        )

        ttk.Label(
            project_card,
            text="ПРОЕКТ",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        ttk.Label(
            project_card,
            text="Aspectehitus OÜ",
            style="Body.TLabel",
        ).pack(anchor="w", pady=3)

        ttk.Button(
            project_card,
            text="Проверить Master Spec",
            command=self.validate_spec,
        ).pack(fill="x", pady=3)

        ttk.Button(
            project_card,
            text="Открыть папку проекта",
            command=lambda: self.open_path(ROOT),
        ).pack(fill="x", pady=3)

        # Карточка агентов
        agent_card = ttk.Frame(
            grid,
            style="Card.TFrame",
            padding=18,
        )
        agent_card.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=(0, 7),
            pady=(7, 0),
        )

        ttk.Label(
            agent_card,
            text="AI AGENTS",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        ttk.Label(
            agent_card,
            text="Координатор и специализированные роли",
            style="Body.TLabel",
        ).pack(anchor="w", pady=3)

        ttk.Button(
            agent_card,
            text="Открыть AI Agents",
            command=lambda: self.notebook.select(self.agents_tab),
        ).pack(fill="x", pady=(8, 3))

        # Карточка результатов
        result_card = ttk.Frame(
            grid,
            style="Card.TFrame",
            padding=18,
        )
        result_card.grid(
            row=1,
            column=1,
            sticky="nsew",
            padx=(7, 0),
            pady=(7, 0),
        )

        ttk.Label(
            result_card,
            text="РЕЗУЛЬТАТЫ",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        ttk.Label(
            result_card,
            text="Просмотр документов и рабочих результатов",
            style="Body.TLabel",
        ).pack(anchor="w", pady=3)

        ttk.Button(
            result_card,
            text="Открыть результаты",
            command=lambda: self.notebook.select(self.results_tab),
        ).pack(fill="x", pady=(8, 3))

        # ============================================
        # AI SERVER — БОЛЬШАЯ КОНСОЛЬ
        # ============================================

        server_header = ttk.Frame(
            self.server_tab,
            style="App.TFrame",
        )
        server_header.pack(fill="x", pady=(0, 10))

        ttk.Label(
            server_header,
            text="AI SERVER · QWEN",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            server_header,
            text="Копировать весь журнал",
            command=self.copy_server_log_all,
        ).pack(side="right")

        server_controls = ttk.Frame(
            self.server_tab,
            style="App.TFrame",
        )
        server_controls.pack(fill="x", pady=(0, 8))

        ttk.Button(
            server_controls,
            text="▶ Запустить сервер",
            command=self.start_server,
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            server_controls,
            text="■ Остановить сервер",
            command=self.stop_server,
        ).pack(side="left", padx=6)

        ttk.Button(
            server_controls,
            text="Обновить статус",
            command=self.refresh_status,
        ).pack(side="left", padx=6)

        ttk.Button(
            server_controls,
            text="Очистить окно",
            command=self.clear_server_console,
        ).pack(side="right")

        # Небольшой монитор процесса и активности Qwen
        monitor_card = ttk.Frame(self.server_tab, style="Card.TFrame", padding=8)
        monitor_card.pack(fill="x", pady=(0, 8))
        ttk.Label(monitor_card, text="МОНИТОР QWEN · обновление каждые 2,5 секунды", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 4))
        self.server_monitor_state_var = tk.StringVar(value="Проверка AI Server...")
        self.server_monitor_process_var = tk.StringVar(value="Процесс: получаю данные...")
        self.server_monitor_activity_var = tk.StringVar(value="AI Activity: проверяю /slots...")
        ttk.Label(monitor_card, textvariable=self.server_monitor_state_var, style="Status.TLabel").pack(anchor="w", pady=1)
        ttk.Label(monitor_card, textvariable=self.server_monitor_process_var, style="Body.TLabel", wraplength=1100).pack(anchor="w", pady=1)
        ttk.Label(monitor_card, textvariable=self.server_monitor_activity_var, style="Body.TLabel", wraplength=1100).pack(anchor="w", pady=1)
        self.server_log_notice = tk.StringVar(
            value="Подключение к журналу..."
        )

        ttk.Label(
            self.server_tab,
            textvariable=self.server_log_notice,
            style="Body.TLabel",
        ).pack(anchor="w", pady=(0, 7))

        self.server_log_view = scrolledtext.ScrolledText(
            self.server_tab,
            wrap="word",
            font=("Menlo", 10),
            bg="#101820",
            fg="#dce6ee",
            insertbackground="#ffffff",
            relief="flat",
            padx=12,
            pady=10,
        )
        self.server_log_view.pack(
            fill="both",
            expand=True,
        )
        self.server_log_view.configure(state="disabled")

        # ============================================
        # TERMINAL — БОЛЬШАЯ РАБОЧАЯ ОБЛАСТЬ
        # ============================================

        terminal_header = ttk.Frame(
            self.terminal_tab,
            style="App.TFrame",
        )
        terminal_header.pack(fill="x", pady=(0, 8))

        ttk.Label(
            terminal_header,
            text="TERMINAL · BASH",
            style="Title.TLabel",
        ).pack(side="left")

        self.terminal_status = tk.StringVar(
            value="Подключение к Bash..."
        )

        ttk.Label(
            terminal_header,
            textvariable=self.terminal_status,
            style="Body.TLabel",
        ).pack(side="left", padx=14)

        ttk.Button(
            terminal_header,
            text="Перезапустить",
            command=self.restart_terminal,
        ).pack(side="right", padx=(5, 0))
        ttk.Button(
            terminal_header,
            text="Копировать последний ответ",
            command=self.copy_last_terminal_answer,
        ).pack(side="right", padx=(6, 0))

        ttk.Button(
            terminal_header,
            text="Очистить",
            command=self.clear_terminal,
        ).pack(side="right", padx=5)

        self.terminal_view = scrolledtext.ScrolledText(
            self.terminal_tab,
            wrap="none",
            font=("Menlo", 11),
            bg="#101820",
            fg="#dce8df",
            insertbackground="#ffffff",
            relief="flat",
            padx=12,
            pady=10,
        )
        self.terminal_view.pack(
            fill="both",
            expand=True,
        )
        self.terminal_view.configure(state="disabled")
        # Отдельная панель полного последнего ответа
        last_answer_card = ttk.Frame(
            self.terminal_tab,
            style="Card.TFrame",
            padding=9,
        )
        last_answer_card.pack(fill="both", expand=False, pady=(8, 5))

        last_answer_header = ttk.Frame(
            last_answer_card,
            style="Card.TFrame",
        )
        last_answer_header.pack(fill="x", pady=(0, 6))

        ttk.Label(
            last_answer_header,
            text="ПОСЛЕДНИЙ ОТВЕТ · ПОЛНЫЙ ВЫВОД",
            style="CardTitle.TLabel",
        ).pack(side="left")

        self.last_answer_notice = tk.StringVar(
            value="Ожидание первой команды."
        )

        ttk.Label(
            last_answer_header,
            textvariable=self.last_answer_notice,
            style="Body.TLabel",
        ).pack(side="right", padx=8)

        self.last_answer_view = scrolledtext.ScrolledText(
            last_answer_card,
            height=10,
            wrap="word",
            font=("Menlo", 10),
            bg="#173b29",
            fg="#f4fff7",
            insertbackground="#ffffff",
            relief="flat",
            padx=10,
            pady=8,
        )
        self.last_answer_view.pack(fill="both", expand=True)

        self.last_answer_view.tag_configure(
            "full_answer",
            background="#244f36",
            foreground="#ffffff",
        )
        self.last_answer_view.configure(state="disabled")
        self.terminal_view.tag_configure(
            "last_answer",
            background="#244734",
            foreground="#f4fff7",
        )

        terminal_copy_row = ttk.Frame(
            self.terminal_tab,
            style="App.TFrame",
        )
        terminal_copy_row.pack(fill="x", pady=(7, 5))

        ttk.Button(
            terminal_copy_row,
            text="Копировать выделенное",
            command=self.copy_terminal_selection,
        ).pack(side="left", padx=(0, 5))

        ttk.Button(
            terminal_copy_row,
            text="Копировать весь вывод",
            command=self.copy_terminal_all,
        ).pack(side="left", padx=5)

        ttk.Button(
            terminal_copy_row,
            text="Вставить из буфера",
            command=self.paste_terminal_clipboard,
        ).pack(side="left", padx=5)

        terminal_input_row = ttk.Frame(
            self.terminal_tab,
            style="Card.TFrame",
            padding=8,
        )
        terminal_input_row.pack(fill="x", pady=(3, 0))

        self.terminal_input = tk.Text(
            terminal_input_row,
            height=4,
            wrap="word",
            font=("Menlo", 11),
            bg="#ffffff",
            fg="#20252b",
            insertbackground="#20252b",
            relief="solid",
            padx=10,
            pady=8,
        )
        self.terminal_input.pack(
            side="left",
            fill="both",
            expand=True,
        )

        terminal_buttons = ttk.Frame(
            terminal_input_row,
            style="Card.TFrame",
        )
        terminal_buttons.pack(
            side="right",
            fill="y",
            padx=(9, 0),
        )

        ttk.Button(
            terminal_buttons,
            text="▶ Выполнить",
            command=self.send_terminal_input,
            style="Accent.TButton",
        ).pack(fill="x", pady=(0, 5))

        ttk.Button(
            terminal_buttons,
            text="■ Ctrl+C",
            command=self.interrupt_terminal,
        ).pack(fill="x", pady=4)

        self.terminal_input.bind(
            "<Return>",
            self._terminal_return,
        )
        self.terminal_input.bind(
            "<Up>",
            self._terminal_history_up,
        )
        self.terminal_input.bind(
            "<Down>",
            self._terminal_history_down,
        )
        self.terminal_input.bind(
            "<Control-c>",
            self._terminal_ctrl_c,
        )

        # ============================================
        # AI AGENTS — ДИНАМИЧЕСКИЙ СПИСОК ЗАДАЧ
        # ============================================

        ttk.Label(
            self.agents_tab,
            text="AI AGENTS И ЗАДАНИЯ",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 8))

        ttk.Label(
            self.agents_tab,
            text=(
                "Выбери этап и задачу. Здесь отображается реальное "
                "состояние подключения сценариев, а не условный статус агента."
            ),
            style="Body.TLabel",
            wraplength=1000,
        ).pack(anchor="w", pady=(0, 12))

        agent_select = ttk.Frame(
            self.agents_tab,
            style="App.TFrame",
        )
        agent_select.pack(fill="x", pady=(0, 10))

        ttk.Label(
            agent_select,
            text="Этап проекта:",
            style="Body.TLabel",
        ).pack(side="left", padx=(0, 8))

        self.agent_stage_var = tk.StringVar()

        self.agent_stage_combo = ttk.Combobox(
            agent_select,
            textvariable=self.agent_stage_var,
            state="readonly",
            width=62,
        )
        self.agent_stage_combo.pack(side="left", padx=(0, 8))
        self.agent_stage_combo.bind(
            "<<ComboboxSelected>>",
            self._on_agent_stage_changed,
        )

        ttk.Button(
            agent_select,
            text="Обновить структуру",
            command=self.refresh_project_structure,
        ).pack(side="left")

        agent_split = ttk.Panedwindow(
            self.agents_tab,
            orient="horizontal",
        )
        agent_split.pack(fill="both", expand=True)

        agent_left = ttk.Frame(
            agent_split,
            style="Card.TFrame",
            padding=10,
        )
        agent_right = ttk.Frame(
            agent_split,
            style="Card.TFrame",
            padding=12,
        )

        agent_split.add(agent_left, weight=2)
        agent_split.add(agent_right, weight=5)

        ttk.Label(
            agent_left,
            text="ЗАДАЧИ ВЫБРАННОГО ЭТАПА",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 8))

        self.agent_task_list = tk.Listbox(
            agent_left,
            font=("Helvetica Neue", 10),
            activestyle="dotbox",
            exportselection=False,
            relief="flat",
            height=16,
        )
        self.agent_task_list.pack(
            fill="both",
            expand=True,
            side="left",
        )
        self.agent_task_list.bind(
            "<<ListboxSelect>>",
            self._on_agent_task_selected,
        )

        agent_scroll = ttk.Scrollbar(
            agent_left,
            orient="vertical",
            command=self.agent_task_list.yview,
        )
        agent_scroll.pack(side="right", fill="y")
        self.agent_task_list.configure(
            yscrollcommand=agent_scroll.set,
        )

        self.agent_task_title_var = tk.StringVar(
            value="Выбери задачу"
        )
        self.agent_task_status_var = tk.StringVar(
            value="Структура ещё загружается"
        )

        ttk.Label(
            agent_right,
            textvariable=self.agent_task_title_var,
            style="CardTitle.TLabel",
            wraplength=700,
        ).pack(anchor="w", pady=(0, 7))

        ttk.Label(
            agent_right,
            textvariable=self.agent_task_status_var,
            style="Body.TLabel",
            wraplength=700,
        ).pack(anchor="w", pady=(0, 10))

        self.agent_task_details = scrolledtext.ScrolledText(
            agent_right,
            wrap="word",
            font=("Menlo", 10),
            bg="#ffffff",
            fg="#20252b",
            padx=10,
            pady=9,
            height=18,
        )
        self.agent_task_details.pack(
            fill="both",
            expand=True,
        )
        self.agent_task_details.configure(state="disabled")

        agent_run_row = ttk.Frame(
            self.agents_tab,
            style="App.TFrame",
        )
        agent_run_row.pack(fill="x", pady=(12, 0))

        self.run_button = ttk.Button(
            agent_run_row,
            text="Выбери задачу",
            command=self.run_selected_task,
            style="Accent.TButton",
            state="disabled",
        )
        self.run_button.pack(side="left")

        ttk.Label(
            agent_run_row,
            text=(
                "Сейчас подключён только проверенный сценарий 7.1. "
                "Остальные задачи отображаются до подключения их запускателей."
            ),
            style="Body.TLabel",
            wraplength=750,
        ).pack(side="left", padx=12)


        # ============================================
        # MASTER SPEC
        # ============================================

        ttk.Label(
            self.spec_tab,
            text="MASTER PROJECT SPECIFICATION",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 12))

        ttk.Label(
            self.spec_tab,
            text=str(MASTER_SPEC),
            style="Body.TLabel",
            wraplength=950,
        ).pack(anchor="w", pady=5)

        ttk.Button(
            self.spec_tab,
            text="Проверить Master Spec",
            command=self.validate_spec,
        ).pack(anchor="w", pady=8)

        ttk.Button(
            self.spec_tab,
            text="Открыть Master Spec",
            command=lambda: self.open_path(MASTER_SPEC),
        ).pack(anchor="w", pady=5)

        ttk.Label(
            self.spec_tab,
            text=(
                "Master Spec является основным источником требований. "
                "Проверенные цитаты извлекаются программно."
            ),
            style="Body.TLabel",
            wraplength=950,
        ).pack(anchor="w", pady=10)

        # ============================================
        # ЭТАПЫ — ДЕРЕВО ПРОЕКТА
        # ============================================

        stage_header = ttk.Frame(
            self.stages_tab,
            style="App.TFrame",
        )
        stage_header.pack(fill="x", pady=(0, 10))

        ttk.Label(
            stage_header,
            text="ЭТАПЫ РАЗРАБОТКИ",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            stage_header,
            text="Обновить",
            command=self.refresh_project_structure,
        ).pack(side="right", padx=4)

        ttk.Button(
            stage_header,
            text="Открыть Master Spec",
            command=lambda: self.open_path(MASTER_SPEC),
        ).pack(side="right", padx=4)

        stages_split = ttk.Panedwindow(
            self.stages_tab,
            orient="horizontal",
        )
        stages_split.pack(fill="both", expand=True)

        stage_left = ttk.Frame(
            stages_split,
            style="Card.TFrame",
            padding=10,
        )
        stage_right = ttk.Frame(
            stages_split,
            style="Card.TFrame",
            padding=12,
        )

        stages_split.add(stage_left, weight=2)
        stages_split.add(stage_right, weight=5)

        ttk.Label(
            stage_left,
            text="СТРУКТУРА ПРОЕКТА",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 8))

        self.stage_tree = ttk.Treeview(
            stage_left,
            show="tree",
            selectmode="browse",
        )
        self.stage_tree.pack(
            fill="both",
            expand=True,
            side="left",
        )
        self.stage_tree.bind(
            "<<TreeviewSelect>>",
            self._on_stage_tree_selected,
        )

        stage_tree_scroll = ttk.Scrollbar(
            stage_left,
            orient="vertical",
            command=self.stage_tree.yview,
        )
        stage_tree_scroll.pack(side="right", fill="y")
        self.stage_tree.configure(
            yscrollcommand=stage_tree_scroll.set,
        )

        ttk.Label(
            stage_right,
            text="ОПИСАНИЕ И ТРЕБОВАНИЯ",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 8))

        self.stage_detail = scrolledtext.ScrolledText(
            stage_right,
            wrap="word",
            font=("Menlo", 10),
            bg="#ffffff",
            fg="#20252b",
            padx=10,
            pady=9,
        )
        self.stage_detail.pack(
            fill="both",
            expand=True,
        )
        self.stage_detail.configure(state="disabled")


        # ============================================
        # РЕЗУЛЬТАТЫ — СПИСОК И ПРОСМОТР
        # ============================================

        result_header = ttk.Frame(
            self.results_tab,
            style="App.TFrame",
        )
        result_header.pack(fill="x", pady=(0, 8))

        ttk.Label(
            result_header,
            text="РЕЗУЛЬТАТЫ ПРОЕКТА",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            result_header,
            text="Обновить список",
            command=self.refresh_results,
        ).pack(side="right", padx=5)

        ttk.Button(
            result_header,
            text="Папка результатов",
            command=lambda: self.open_path(RESULTS),
        ).pack(side="right", padx=5)

        results_split = ttk.Panedwindow(
            self.results_tab,
            orient="horizontal",
        )
        results_split.pack(fill="both", expand=True)

        result_left = ttk.Frame(
            results_split,
            style="Card.TFrame",
            padding=7,
        )
        result_right = ttk.Frame(
            results_split,
            style="Card.TFrame",
            padding=7,
        )

        results_split.add(result_left, weight=1)
        results_split.add(result_right, weight=4)

        ttk.Label(
            result_left,
            text="Markdown-файлы",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 7))

        self.result_list = tk.Listbox(
            result_left,
            font=("Helvetica Neue", 10),
            activestyle="dotbox",
            relief="flat",
        )
        self.result_list.pack(fill="both", expand=True)

        self.result_list.bind(
            "<<ListboxSelect>>",
            self.show_selected_result,
        )

        ttk.Label(
            result_right,
            text="Предварительный просмотр",
            style="CardTitle.TLabel",
        ).pack(anchor="w", pady=(0, 7))

        self.result_preview = scrolledtext.ScrolledText(
            result_right,
            wrap="word",
            font=("Menlo", 10),
            bg="#ffffff",
            fg="#20252b",
            padx=10,
            pady=9,
        )
        self.result_preview.pack(fill="both", expand=True)
        self.result_preview.configure(state="disabled")

        self.result_paths = []
        self.refresh_results()

        # ============================================
        # ЖУРНАЛ
        # ============================================

        journal_header = ttk.Frame(
            self.journal_tab,
            style="App.TFrame",
        )
        journal_header.pack(fill="x", pady=(0, 8))

        ttk.Label(
            journal_header,
            text="ЖУРНАЛ РАБОТЫ",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            journal_header,
            text="Копировать весь журнал",
            command=self.copy_app_log_all,
        ).pack(side="right", padx=5)

        ttk.Button(
            journal_header,
            text="Открыть файл",
            command=lambda: self.open_path(APP_LOG),
        ).pack(side="right", padx=5)

        ttk.Button(
            journal_header,
            text="Очистить",
            command=self.clear_log,
        ).pack(side="right", padx=5)

        self.log_view = scrolledtext.ScrolledText(
            self.journal_tab,
            wrap="word",
            font=("Menlo", 10),
            bg="#171b20",
            fg="#e5e9ed",
            insertbackground="#ffffff",
            relief="flat",
            padx=12,
            pady=10,
        )
        self.log_view.pack(fill="both", expand=True)
        self.log_view.configure(state="disabled")

        # Горячие клавиши macOS
        for widget in (
            self.terminal_input,
            self.terminal_view,
            self.server_log_view,
            self.log_view,
            self.result_preview,
        ):
            widget.bind(
                "<Command-c>",
                self._clipboard_copy_event,
            )
            widget.bind(
                "<Command-a>",
                self._clipboard_select_all_event,
            )

        self.terminal_input.bind(
            "<Command-v>",
            self._clipboard_paste_event,
        )

        self.refresh_project_structure()

    def _copy_text_widget(self, widget, all_text=False) -> bool:
        try:
            if all_text:
                value = widget.get("1.0", "end-1c")
            else:
                value = widget.get("sel.first", "sel.last")

            if not value:
                return False

            self.root.clipboard_clear()
            self.root.clipboard_append(value)
            self.root.update_idletasks()
            return True

        except tk.TclError:
            return False


    def _clipboard_copy_event(self, event):
        self._copy_text_widget(event.widget)
        return "break"


    def _clipboard_select_all_event(self, event):
        try:
            event.widget.tag_add("sel", "1.0", "end-1c")
            event.widget.mark_set("insert", "end-1c")
            event.widget.see("insert")
        except tk.TclError:
            pass

        return "break"


    def _clipboard_paste_event(self, event):
        self.paste_terminal_clipboard()
        return "break"


    def paste_terminal_clipboard(self) -> None:
        try:
            value = self.root.clipboard_get()

            try:
                self.terminal_input.delete("sel.first", "sel.last")
            except tk.TclError:
                pass

            self.terminal_input.insert("insert", value)
            self.terminal_input.focus_set()

        except tk.TclError as error:
            self.log(f"Буфер обмена недоступен: {error}")


    def copy_terminal_selection(self) -> None:
        if self._copy_text_widget(self.terminal_view):
            self.log("Выделенный текст Terminal скопирован.")
        else:
            self.log("Сначала выдели текст в Terminal.")


    def copy_terminal_all(self) -> None:
        if self._copy_text_widget(self.terminal_view, all_text=True):
            self.log("Весь вывод Terminal скопирован.")


    def copy_server_log_all(self) -> None:
        if self._copy_text_widget(self.server_log_view, all_text=True):
            self.log("Журнал AI Server скопирован.")


    def copy_app_log_all(self) -> None:
        if self._copy_text_widget(self.log_view, all_text=True):
            self.log("Журнал приложения скопирован.")


    def refresh_results(self) -> None:
        self.RESULTS_FILES = sorted(
            RESULTS.glob("*.md"),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )

        self.result_paths = self.RESULTS_FILES
        self.result_list.delete(0, "end")

        for item in self.result_paths:
            self.result_list.insert("end", item.name)

        if self.result_paths:
            self.result_list.selection_set(0)
            self.show_selected_result()


    def show_selected_result(self, event=None) -> None:
        selected = self.result_list.curselection()

        if not selected:
            return

        index = selected[0]

        if index >= len(self.result_paths):
            return

        path = self.result_paths[index]

        try:
            content = path.read_text(
                encoding="utf-8",
                errors="replace",
            )

            if len(content) > 1_000_000:
                content = (
                    content[:1_000_000]
                    + "\n\n[Просмотр ограничен одним мегабайтом.]"
                )

        except OSError as error:
            content = f"Не удалось прочитать файл:\n{error}"

        self.result_preview.configure(state="normal")
        self.result_preview.delete("1.0", "end")
        self.result_preview.insert("1.0", content)
        self.result_preview.configure(state="disabled")

    def log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{timestamp}] {message}"
        self.root.after(0, self._append_log, line)

    def _append_log(self, line: str) -> None:
        self.log_view.configure(state="normal")
        self.log_view.insert("end", line + "\n")
        self.log_view.see("end")
        self.log_view.configure(state="disabled")
        try:
            LOGS.mkdir(parents=True, exist_ok=True)
            with self.log_lock, APP_LOG.open("a", encoding="utf-8") as file:
                file.write(line + "\n")
        except OSError:
            pass

    def clear_log(self) -> None:
        self.log_view.configure(state="normal")
        self.log_view.delete("1.0", "end")
        self.log_view.configure(state="disabled")

    def open_path(self, path: Path) -> None:
        if not path.exists():
            messagebox.showerror("Файл не найден", f"Не найден путь:\n{path}")
            return
        try:
            subprocess.Popen(["open", str(path)])
        except OSError as error:
            messagebox.showerror("Ошибка", str(error))

    def start_terminal(self) -> None:
        if (
            self.terminal_process is not None
            and self.terminal_process.poll() is None
        ):
            return

        try:
            process = subprocess.Popen(
                [
                    str(PYTHON),
                    "-u",
                    str(TERMINAL_HELPER),
                    str(ROOT),
                ],
                cwd=ROOT,
                env=os.environ.copy(),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=0,
            )

            self.terminal_process = process
            self.terminal_status.set("Запуск Bash...")

            self.terminal_reader_thread = threading.Thread(
                target=self._terminal_reader,
                args=(process,),
                daemon=True,
            )
            self.terminal_reader_thread.start()
            self.log("Интерактивная Bash-сессия запускается.")

        except OSError as error:
            self.terminal_status.set("Ошибка запуска Bash")
            self.log(f"Ошибка запуска Bash: {error}")


    def _terminal_reader(self, process) -> None:
        if process.stdout is None:
            return

        try:
            while True:
                data = os.read(process.stdout.fileno(), 4096)
                if not data:
                    break

                output = data.decode(
                    "utf-8",
                    errors="replace",
                ).replace("\r\n", "\n").replace("\r", "\n")

                try:
                    self.root.after(
                        0,
                        self._append_terminal_output,
                        output,
                    )
                except (tk.TclError, RuntimeError):
                    break

        except OSError:
            pass

        try:
            code = process.wait()
            self.root.after(
                0,
                self._terminal_finished,
                process,
                code,
            )
        except (OSError, tk.TclError, RuntimeError):
            pass


    def _append_terminal_output(self, output: str) -> None:
        marker = self.terminal_prompt_marker
        data = self.terminal_marker_pending + output
        self.terminal_marker_pending = ""

        while True:
            position = data.find(marker)

            if position >= 0:
                self._write_terminal_visible(data[:position])
                data = data[position + len(marker):]
                self._finish_terminal_capture()
                continue

            overlap = min(len(data), len(marker) - 1)
            while overlap > 0 and not marker.startswith(data[-overlap:]):
                overlap -= 1

            if overlap:
                self.terminal_marker_pending = data[-overlap:]
                visible = data[:-overlap]
            else:
                visible = data

            self._write_terminal_visible(visible)
            break


    def _terminal_finished(self, process, code: int) -> None:
        if self.terminal_marker_pending:
            pending = self.terminal_marker_pending
            self.terminal_marker_pending = ""
            self._write_terminal_visible(pending)

        self._finish_terminal_capture()

        if self.terminal_process is process:
            self.terminal_process = None

        self.terminal_status.set(f"Сессия завершена · код {code}")
        self._append_terminal_output(
            f"\n[Сессия Bash завершена: {code}]\n"
        )


    def _write_terminal_visible(self, text: str) -> None:
        if not text:
            return

        if self.terminal_capture_active:
            self.terminal_capture_text += text

        self.terminal_view.configure(state="normal")
        self.terminal_view.insert("end", text)
        self.terminal_view.see("end")

        count = int(self.terminal_view.index("end-1c").split(".")[0])
        if count > 5000:
            self.terminal_view.delete("1.0", "1000.0")

        self.terminal_view.configure(state="disabled")

        if "Aspectehitus Bash Terminal ready" in text:
            self.terminal_status.set(f"Подключён · {ROOT} · .venv")

    def _clean_terminal_command_echo(self, raw: str, command: str):
        text = raw.replace("\r\n", "\n").replace("\r", "\n")

        end = len(text)
        while end > 0 and text[end - 1] == "\n":
            end -= 1

        return text[:end], 0, end

    def _finish_terminal_capture(self) -> None:
        if not self.terminal_capture_active:
            return

        answer, _, _ = self._clean_terminal_command_echo(
            self.terminal_capture_text,
            self.terminal_capture_command,
        )

        capture_id = getattr(
            self,
            "current_terminal_capture_id",
            0,
        )

        self.last_terminal_answer = answer
        self.last_terminal_answer_counter = capture_id

        self.terminal_capture_active = False
        self.terminal_capture_command = ""
        self.terminal_capture_text = ""

        self._render_last_terminal_answer()

        if answer:
            self.log(
                f"Ответ #{capture_id} готов: "
                f"{len(answer)} символов, "
                f"{len(answer.splitlines())} строк."
            )
        else:
            self.log(
                f"Команда #{capture_id} завершилась без текстового вывода."
            )

    def _render_last_terminal_answer(self) -> None:
        if not hasattr(self, "last_answer_view"):
            return

        if self.terminal_capture_active:
            content = (
                "Команда выполняется. "
                "Полный ответ появится после её завершения."
            )
            notice = "Выполняется..."
            is_answer = False
        else:
            content = self.last_terminal_answer
            is_answer = bool(content.strip())

            if is_answer:
                answer_id = getattr(
                    self,
                    "last_terminal_answer_counter",
                    0,
                )
                char_count = len(content)
                line_count = len(content.splitlines())
                notice = (
                    f"Ответ #{answer_id} · "
                    f"{char_count:,} символов · "
                    f"{line_count:,} строк"
                )
            else:
                content = "Последняя команда пока не вернула текстовый ответ."
                notice = "Нет текстового ответа"

        self.last_answer_view.configure(state="normal")
        self.last_answer_view.delete("1.0", "end")
        self.last_answer_view.tag_remove(
            "full_answer",
            "1.0",
            "end",
        )
        self.last_answer_view.insert("1.0", content)

        if is_answer:
            self.last_answer_view.tag_add(
                "full_answer",
                "1.0",
                "end-1c",
            )
            self.last_answer_view.tag_raise("full_answer")

        self.last_answer_view.configure(state="disabled")
        self.last_answer_view.see("1.0")
        self.last_answer_notice.set(notice)

    def copy_last_terminal_answer(self) -> None:
        if self.terminal_capture_active:
            self.log("Команда ещё выполняется. Дождись завершения.")
            return

        answer = self.last_terminal_answer
        answer_id = getattr(self, "last_terminal_answer_counter", 0)

        if not answer.strip() or answer_id == 0:
            self.log("Нет готового ответа для копирования.")
            return

        encoded = answer.encode("utf-8")

        try:
            subprocess.run(
                ["/usr/bin/pbcopy"],
                input=encoded,
                check=True,
                timeout=15,
            )

            check = subprocess.run(
                ["/usr/bin/pbpaste"],
                capture_output=True,
                check=True,
                timeout=15,
            )

            if check.stdout != encoded:
                raise RuntimeError(
                    "Проверка системного буфера не пройдена."
                )

            self.log(
                f"Ответ #{answer_id} скопирован полностью: "
                f"{len(answer)} символов, "
                f"{len(answer.splitlines())} строк."
            )

        except (OSError, subprocess.SubprocessError, RuntimeError) as error:
            self.log(f"Ошибка копирования полного ответа: {error}")

    def send_terminal_input(self) -> None:
        process = self.terminal_process

        if process is None or process.poll() is not None:
            self.start_terminal()
            process = self.terminal_process

        if process is None or process.stdin is None:
            return

        command = self.terminal_input.get("1.0", "end-1c")
        if not command.strip():
            return

        if self.terminal_capture_active:
            self.log("Предыдущая команда ещё выполняется.")
            return

        # Показываем введённый текст до начала захвата ответа.
        # Благодаря этому команда не попадёт в скопированный результат.
        self._write_terminal_visible(command + "\n")

        counter = getattr(self, "terminal_capture_counter", 0) + 1
        self.terminal_capture_counter = counter
        self.current_terminal_capture_id = counter

        self.terminal_capture_active = True
        self.terminal_capture_command = command
        self.terminal_capture_text = ""

        self.last_terminal_answer = ""
        self.last_terminal_answer_counter = 0

        self.terminal_view.tag_remove("last_answer", "1.0", "end")
        self.terminal_view.mark_set("terminal_capture_start", "end-1c")
        self.terminal_view.mark_gravity("terminal_capture_start", "left")

        if hasattr(self, "_render_last_terminal_answer"):
            self._render_last_terminal_answer()

        wrapped = (
            "eval " + shlex.quote(command)
            + "; __ae_status=$?; "
            + "printf '\\036AE_PROMPT_BOUNDARY\\037';\n"
        )

        try:
            with self.terminal_write_lock:
                process.stdin.write(wrapped.encode("utf-8"))
                process.stdin.flush()

            if not self.terminal_history or self.terminal_history[-1] != command:
                self.terminal_history.append(command)

            self.terminal_history_pos = len(self.terminal_history)
            self.terminal_input.delete("1.0", "end")

            self.log(f"Многострочная команда #{counter} отправлена целиком.")

        except (OSError, BrokenPipeError) as error:
            self.terminal_capture_active = False
            self.terminal_capture_command = ""
            self.terminal_capture_text = ""

            if hasattr(self, "_render_last_terminal_answer"):
                self._render_last_terminal_answer()

            self.log(f"Ошибка передачи команды Bash: {error}")
























            # Файл журнала на диске не удаляется.

    def _terminal_return(self, event):
        if event.state & 0x1:
            self.terminal_input.insert("insert", "\n")
            return "break"

        self.send_terminal_input()
        return "break"

    def _terminal_ctrl_c(self, event):
        self.interrupt_terminal()
        return "break"

    def _terminal_history_up(self, event):
        if not self.terminal_history:
            return "break"

        if self.terminal_history_pos > 0:
            self.terminal_history_pos -= 1

        self.terminal_input.delete("1.0", "end")
        self.terminal_input.insert(
            "1.0",
            self.terminal_history[self.terminal_history_pos],
        )
        return "break"

    def _terminal_history_down(self, event):
        if not self.terminal_history:
            return "break"

        if self.terminal_history_pos < len(self.terminal_history) - 1:
            self.terminal_history_pos += 1
            value = self.terminal_history[self.terminal_history_pos]
        else:
            self.terminal_history_pos = len(self.terminal_history)
            value = ""

        self.terminal_input.delete("1.0", "end")
        self.terminal_input.insert("1.0", value)
        return "break"

    def interrupt_terminal(self) -> None:
        process = self.terminal_process

        if (
            process is None
            or process.poll() is not None
            or process.stdin is None
        ):
            return

        try:
            with self.terminal_write_lock:
                process.stdin.write(b"\x03")
                process.stdin.flush()
        except OSError as error:
            self.log(f"Ошибка Ctrl+C: {error}")

    def clear_terminal(self) -> None:
        self.terminal_view.configure(state="normal")
        self.terminal_view.delete("1.0", "end")
        self.terminal_view.tag_remove("last_answer", "1.0", "end")
        self.terminal_view.configure(state="disabled")

        self.last_terminal_answer = ""
        self.last_terminal_answer_counter = 0
        self._render_last_terminal_answer()

        if self.terminal_capture_active:
            self.terminal_capture_text = ""
            self.terminal_view.mark_set(
                "terminal_capture_start",
                "end-1c",
            )
            self.terminal_view.mark_gravity(
                "terminal_capture_start",
                "left",
            )

    def restart_terminal(self) -> None:
        self.stop_terminal()
        self.start_terminal()

    def stop_terminal(self) -> None:
        process = self.terminal_process
        self.terminal_process = None

        if process is None:
            return

        try:
            if process.stdin is not None:
                process.stdin.close()

            process.wait(timeout=3)

        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()

        except OSError:
            pass

        self.terminal_status.set("Терминал закрыт")

    def _refresh_server_console_notice(self) -> None:
        pids = find_project_server_pids()

        if len(pids) > 1:
            notice = (
                f"Обнаружено несколько процессов сервера: {pids}. "
                "Управление требует проверки."
            )
        elif len(pids) == 1:
            try:
                stored_pid = int(
                    SERVER_PID_FILE.read_text(encoding="utf-8").strip()
                )
            except (OSError, ValueError):
                stored_pid = None

            if stored_pid == pids[0]:
                notice = (
                    f"Сервер запущен через Control Center · PID {pids[0]}. "
                    "Вывод отображается ниже."
                )
            else:
                notice = (
                    f"Сервер работает извне · PID {pids[0]}. "
                    "Для отображения новых сообщений запусти его через панель."
                )
        else:
            notice = (
                "Сервер остановлен. После запуска через Control Center "
                "его сообщения будут отображаться здесь."
            )

        self.server_log_notice.set(notice)

    def _append_server_console(self, content: str) -> None:
        if not content:
            return

        self.server_log_view.configure(state="normal")
        self.server_log_view.insert("end", content)

        if not content.endswith("\\n"):
            self.server_log_view.insert("end", "\\n")

        self.server_log_view.see("end")
        self.server_log_view.configure(state="disabled")

    def _load_server_log_initial(self) -> None:
        try:
            if not SERVER_LOG.exists():
                self.server_log_offset = 0
                return

            with SERVER_LOG.open("rb") as file:
                file.seek(0, 2)
                size = file.tell()

                # Отображаем последние 48 КБ истории.
                start = max(0, size - 48 * 1024)
                file.seek(start)
                data = file.read()

            self.server_log_offset = size

            if start > 0:
                first_line = data.find(b"\\n")
                if first_line >= 0:
                    data = data[first_line + 1:]

            if data:
                self._append_server_console(
                    data.decode("utf-8", errors="replace")
                )

        except OSError as error:
            self.log(f"Ошибка чтения журнала сервера: {error}")

    def _poll_server_log(self) -> None:
        try:
            if SERVER_LOG.exists():
                with SERVER_LOG.open("rb") as file:
                    file.seek(0, 2)
                    size = file.tell()

                    if size < self.server_log_offset:
                        self.server_log_offset = 0

                    if size > self.server_log_offset:
                        file.seek(self.server_log_offset)
                        data = file.read()
                        self.server_log_offset = file.tell()

                        if data:
                            self._append_server_console(
                                data.decode("utf-8", errors="replace")
                            )

        except (OSError, tk.TclError) as error:
            self.server_log_notice.set(
                f"Ошибка чтения журнала: {error}"
            )

        try:
            self.root.after(500, self._poll_server_log)
        except tk.TclError:
            pass

    def clear_server_console(self) -> None:
        self.server_log_view.configure(state="normal")
        self.server_log_view.delete("1.0", "end")
        self.server_log_view.configure(state="disabled")

    def refresh_status(self) -> None:
        healthy = server_is_healthy()
        if healthy:
            self.server_status.set("Работает · http://127.0.0.1:9931 · API доступен")
            self.server_dot.configure(fg="#2e9d61")
        else:
            self.server_status.set("Остановлен или не отвечает")
            self.server_dot.configure(fg="#c44d4d")

        self._refresh_server_console_notice()

    def _periodic_status(self) -> None:
        self.refresh_status()
        self.root.after(5000, self._periodic_status)

    def _poll_server_monitor(self) -> None:
        if not self.server_monitor_busy:
            self.server_monitor_busy = True
            try:
                threading.Thread(target=self._collect_server_monitor, name="qwen-server-monitor", daemon=True).start()
            except Exception as error:
                self.server_monitor_busy = False
                try:
                    self.server_monitor_state_var.set(f"Монитор не запустился: {error}")
                except Exception:
                    pass
        try:
            self.root.after(2500, self._poll_server_monitor)
        except tk.TclError:
            pass

    def _collect_server_monitor(self) -> None:
        data = {"state": "Проверка AI Server...", "process": "Процесс: нет данных", "activity": "AI Activity: нет данных"}
        try:
            pids = find_project_server_pids()
            healthy = server_is_healthy()
            if healthy and pids:
                data["state"] = "AI SERVER: РАБОТАЕТ · API отвечает"
            elif healthy:
                data["state"] = "AI SERVER: API отвечает · PID не определён"
            elif pids:
                data["state"] = "AI SERVER: процесс найден · API не отвечает"
            else:
                data["state"] = "AI SERVER: ОСТАНОВЛЕН или недоступен"

            if pids:
                rows = []
                for pid in pids[:3]:
                    try:
                        p = subprocess.run(["ps", "-p", str(pid), "-o", "pid=,%cpu=,%mem=,etime=,rss=,state="], capture_output=True, text=True, timeout=2, check=False)
                        fields = p.stdout.split()
                        if p.returncode == 0 and len(fields) >= 6:
                            pid_s, cpu_s, mem_s, elapsed, rss_s, state_s = fields[:6]
                            try:
                                ram = f"{int(rss_s) / 1048576:.2f} GB"
                            except ValueError:
                                ram = f"{rss_s} KB"
                            rows.append(f"PID {pid_s} · CPU {cpu_s}% avg · RAM {ram} ({mem_s}%) · uptime {elapsed} · state {state_s}")
                        else:
                            rows.append(f"PID {pid}: показатели процесса недоступны")
                    except Exception as exc:
                        rows.append(f"PID {pid}: ошибка чтения показателей ({str(exc)[:80]})")
                data["process"] = "\n".join(rows)
            else:
                data["process"] = "Процесс llama-server на порту 9931 не найден."

            if healthy:
                try:
                    with urllib.request.urlopen("http://127.0.0.1:9931/slots", timeout=1.5) as response:
                        slots = json.loads(response.read().decode("utf-8"))
                    if isinstance(slots, list):
                        active = [s for s in slots if isinstance(s, dict) and s.get("is_processing") is True]
                        if active:
                            ids = ", ".join(str(s.get("id", "?")) for s in active)
                            data["activity"] = f"AI Activity: ГЕНЕРАЦИЯ АКТИВНА · занято {len(active)}/{len(slots)} · slot ID: {ids}"
                        else:
                            data["activity"] = f"AI Activity: ОЖИДАНИЕ · активных генераций нет · свободно слотов: {len(slots)}/{len(slots)}"
                    else:
                        data["activity"] = "AI Activity: /slots вернул неожиданный формат."
                except Exception as exc:
                    data["activity"] = f"AI Activity: /slots недоступен ({str(exc)[:90]})."
            else:
                data["activity"] = "AI Activity: нет данных — API /health не отвечает."
        except Exception as exc:
            data["state"] = f"Ошибка мониторинга: {str(exc)[:120]}"
        try:
            self.root.after(0, self._update_server_monitor, data)
        except Exception:
            self.server_monitor_busy = False

    def _update_server_monitor(self, data: dict) -> None:
        self.server_monitor_busy = False
        try:
            self.server_monitor_state_var.set(data.get("state", "Состояние не определено"))
            self.server_monitor_process_var.set(data.get("process", "Процесс: нет данных"))
            self.server_monitor_activity_var.set(data.get("activity", "AI Activity: нет данных"))
        except tk.TclError:
            pass

    def _detach_current_tab(self) -> None:
        selected = self.notebook.select()
        if not selected:
            return

        frame = self.root.nametowidget(selected)
        win = str(frame)

        if win in self.detached_tabs:
            return

        try:
            tab_index = int(self.notebook.index(frame))
            tab_options = dict(self.notebook.tab(frame))
            title = tab_options.get("text") or "Aspectehitus"
        except Exception as error:
            self.log(f"Не удалось прочитать вкладку: {error}")
            return

        self.notebook.forget(frame)
        managed = False
        callback = None

        try:
            self.root.tk.call("wm", "manage", win)
            managed = True

            callback = self.root.register(
                lambda f=frame: self._reattach_tab(f)
            )

            self.root.tk.call(
                "wm", "protocol", win, "WM_DELETE_WINDOW", callback
            )
            self.root.tk.call(
                "wm", "title", win, f"{title} — Aspectehitus"
            )
            self.root.tk.call("wm", "geometry", win, "1100x800")
            self.root.tk.call("wm", "minsize", win, 820, 600)

            self.detached_tabs[win] = {
                "frame": frame,
                "index": tab_index,
                "options": tab_options,
                "callback": callback,
            }

            self.root.tk.call("wm", "deiconify", win)
            self.log(f"Вкладка «{title}» открыта отдельным окном.")

        except Exception as error:
            if callback:
                try:
                    self.root.deletecommand(callback)
                except Exception:
                    pass

            if managed:
                try:
                    self.root.tk.call("wm", "forget", win)
                except Exception:
                    pass

            try:
                end = int(self.notebook.index("end"))
                self.notebook.insert(
                    min(tab_index, end),
                    frame,
                    **tab_options,
                )
            except Exception as restore_error:
                self.log(f"Ошибка возврата вкладки: {restore_error}")

            self.log(f"Не удалось отделить вкладку: {error}")


    def _reattach_tab(self, frame, select=True) -> None:
        win = str(frame)
        info = self.detached_tabs.get(win)

        if info is None:
            return

        try:
            self.root.tk.call(
                "wm", "protocol", win, "WM_DELETE_WINDOW", ""
            )
        except Exception:
            pass

        try:
            self.root.tk.call("wm", "forget", win)

            end = int(self.notebook.index("end"))
            position = min(info["index"], end)

            self.notebook.insert(
                position,
                frame,
                **info["options"],
            )

            del self.detached_tabs[win]

            callback = info.get("callback")
            if callback:
                try:
                    self.root.deletecommand(callback)
                except Exception:
                    pass

            if select:
                self.notebook.select(frame)

            self.log("Вкладка возвращена в основное окно.")

        except Exception as error:
            self.log(f"Ошибка возврата вкладки: {error}")


    def _reattach_all_tabs(self) -> None:
        frames = [
            info["frame"]
            for info in list(self.detached_tabs.values())
        ]

        if not frames:
            self.log("Отдельных окон нет.")
            return

        for frame in frames:
            self._reattach_tab(frame, select=False)

        self.log("Возврат отдельных вкладок завершён.")


    def start_server(self, on_ready=None) -> None:
        if server_is_healthy():
            self.log("AI-сервер уже работает.")
            self.refresh_status()
            if on_ready:
                on_ready()
            return

        if self.server_thread and self.server_thread.is_alive():
            self.log("Запуск AI-сервера уже выполняется.")
            return

        existing_pids = find_project_server_pids()
        if len(existing_pids) > 1:
            messagebox.showerror(
                "Обнаружено несколько серверов",
                f"Найдены процессы: {existing_pids}. Новый сервер запускать небезопасно.",
            )
            return
        if len(existing_pids) == 1:
            self.log(
                f"Обнаружен уже запущенный процесс llama-server (PID {existing_pids[0]}). "
                "Ожидаем готовности API, не создавая второй процесс."
            )
            self.server_thread = threading.Thread(
                target=self._wait_server,
                args=(existing_pids[0], on_ready),
                daemon=True,
            )
            self.server_thread.start()
            return

        if not LLAMA_SERVER.exists() or not MODEL.exists():
            messagebox.showerror("Не найдены компоненты", "Проверь llama-server и файл модели Qwen.")
            return

        LOGS.mkdir(parents=True, exist_ok=True)
        command = [
            str(LLAMA_SERVER),
            "-m", str(MODEL),
            "--host", "127.0.0.1",
            "--port", "9931",
            "-c", "4096",
            "-t", "4",
            "-ngl", "0",
            "--device", "none",
            "--fit", "off",
            "--reasoning", "off",
            "--cors-origins", "localhost",
        ]

        try:
            with SERVER_LOG.open("a", encoding="utf-8") as log_file:
                process = subprocess.Popen(
                    command,
                    cwd=Path.home() / "AI" / "llama.cpp",
                    stdin=subprocess.DEVNULL,
                    stdout=log_file,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                    close_fds=True,
                )
            SERVER_PID_FILE.write_text(str(process.pid), encoding="utf-8")
            self.log(f"Запрос на запуск AI-сервера отправлен. PID: {process.pid}")
        except OSError as error:
            messagebox.showerror("Не удалось запустить сервер", str(error))
            return

        self.server_thread = threading.Thread(
            target=self._wait_server,
            args=(process.pid, on_ready),
            daemon=True,
        )
        self.server_thread.start()

    def _wait_server(self, pid: int, on_ready) -> None:
        for _ in range(90):
            if server_is_healthy(timeout=1.0):
                self.log("AI-сервер готов: API отвечает.")
                self.root.after(0, self.refresh_status)
                if on_ready:
                    self.root.after(0, on_ready)
                return
            time.sleep(1)
        self.log("Сервер не подтвердил готовность за 90 секунд. Проверь журнал llama-server.")
        self.root.after(0, self.refresh_status)
        self.root.after(0, lambda: messagebox.showerror(
            "AI-сервер не запустился",
            f"Не удалось дождаться API. Проверь журнал:\n{SERVER_LOG}\nPID процесса: {pid}",
        ))

    def stop_server(self) -> None:
        pids = find_project_server_pids()
        if not pids:
            if server_is_healthy():
                messagebox.showwarning(
                    "Сервер найден, процесс не распознан",
                    "API отвечает, но процесс не совпал с точной командой запуска. "
                    "Панель не будет завершать неизвестный процесс.",
                )
            else:
                self.log("Подходящий процесс AI-сервера не найден.")
            self.refresh_status()
            return

        if len(pids) > 1:
            messagebox.showerror(
                "Несколько процессов",
                f"Найдено несколько подходящих процессов: {pids}. Остановка отменена.",
            )
            return

        pid = pids[0]
        if not messagebox.askyesno(
            "Остановить AI-сервер?",
            f"Будет отправлен сигнал завершения только процессу llama-server для Qwen на порту 9931.\nPID: {pid}\n\nПродолжить?",
        ):
            return

        try:
            os.kill(pid, signal.SIGTERM)
            self.log(f"Сигнал корректной остановки отправлен процессу {pid}.")
        except ProcessLookupError:
            self.log("Процесс уже завершился.")
        except PermissionError:
            messagebox.showerror("Нет доступа", "macOS не разрешила остановить процесс.")
        except OSError as error:
            messagebox.showerror("Ошибка остановки", str(error))
        self.root.after(1500, self.refresh_status)

    def validate_spec(self) -> None:
        try:
            sys.path.insert(0, str(ROOT))
            from agents.master_spec import validate_master_spec, available_sections
            result = validate_master_spec()
            sections = available_sections()
            if not result["valid"]:
                self.log(f"Master Spec: ОШИБКА {result}")
                messagebox.showerror("Проверка Master Spec", str(result))
                return

            # Validate the task configuration files too.
            stages = json.loads((CONFIG / "stages.json").read_text(encoding="utf-8"))
            subtask_file = CONFIG / "stage7_subtasks.json"
            subtasks = json.loads(subtask_file.read_text(encoding="utf-8"))
            self.log(f"Master Spec: OK · {len(sections)} разделов.")
            self.log(f"Конфигурация: OK · {len(stages)} этапов, {len(subtasks)} подзадач этапа 7.")
            messagebox.showinfo(
                "Проверка завершена",
                f"Master Spec: {len(sections)} разделов — OK\n"
                f"Этапы: {len(stages)} — OK\n"
                f"Подзадачи этапа 7: {len(subtasks)} — OK",
            )
        except Exception as error:
            self.log(f"Ошибка проверки проекта: {error}")
            messagebox.showerror("Ошибка проверки", str(error))

    def refresh_project_structure(self) -> None:
        """Загружает этапы, подзадачи и привязки к Master Spec из JSON."""
        try:
            self.project_stages = json.loads(
                (CONFIG / "stages.json").read_text(encoding="utf-8")
            )
            self.project_subtasks = json.loads(
                (CONFIG / "stage7_subtasks.json").read_text(encoding="utf-8")
            )
            self.project_stage_sections = json.loads(
                (CONFIG / "stage_spec_sections.json").read_text(encoding="utf-8")
            )

            if not isinstance(self.project_stages, list):
                raise ValueError("stages.json должен содержать список этапов.")
            if not isinstance(self.project_subtasks, list):
                raise ValueError("stage7_subtasks.json должен содержать список задач.")

            self._populate_stage_tree()
            self._populate_agent_stage_choices()

            self.log(
                f"Структура проекта загружена: "
                f"{len(self.project_stages)} этапов, "
                f"{len(self.project_subtasks)} подзадач этапа 7."
            )

        except Exception as error:
            self.log(f"Ошибка загрузки структуры проекта: {error}")
            messagebox.showerror(
                "Ошибка конфигурации",
                f"Не удалось загрузить этапы и задачи:\n{error}",
            )

    def _populate_stage_tree(self) -> None:
        self.stage_tree.delete(*self.stage_tree.get_children())
        self.stage_tree_items = {}

        for stage in sorted(
            self.project_stages,
            key=lambda item: int(item.get("id", 0)),
        ):
            stage_id = str(stage.get("id"))
            iid = f"stage-{stage_id}"

            self.stage_tree.insert(
                "",
                "end",
                iid=iid,
                text=f"{stage_id}. {stage.get('title', 'Без названия')}",
                open=(stage_id == "7"),
            )
            self.stage_tree_items[iid] = ("stage", stage)

            if stage_id == "7":
                for task in self.project_subtasks:
                    task_id = str(task.get("id"))
                    task_iid = f"subtask-{task_id}"

                    self.stage_tree.insert(
                        iid,
                        "end",
                        iid=task_iid,
                        text=f"{task_id}. {task.get('title', 'Без названия')}",
                    )
                    self.stage_tree_items[task_iid] = ("subtask", task)

        default_iid = "stage-7"
        if default_iid in self.stage_tree_items:
            self.stage_tree.selection_set(default_iid)
            self.stage_tree.focus(default_iid)
            self._on_stage_tree_selected()
        elif self.project_stages:
            first_iid = f"stage-{self.project_stages[0].get('id')}"
            self.stage_tree.selection_set(first_iid)
            self._on_stage_tree_selected()

    def _on_stage_tree_selected(self, event=None) -> None:
        selection = self.stage_tree.selection()
        if not selection:
            return

        record = self.stage_tree_items.get(selection[0])
        if not record:
            return

        kind, item = record
        item_id = str(item.get("id", ""))

        if kind == "stage":
            section_ids = self.project_stage_sections.get(item_id, [])
            lines = [
                f"ЭТАП {item_id}. {item.get('title', '')}",
                "",
                "ОПИСАНИЕ ЗАДАЧИ",
                str(item.get("task", "")).strip(),
                "",
                "РАЗДЕЛЫ MASTER SPEC",
                ", ".join(str(x) for x in section_ids)
                if section_ids else "Привязки не указаны.",
            ]

            if item_id == "7":
                lines.extend([
                    "",
                    "ПОДЗАДАЧИ",
                    *[
                        f"{task.get('id')}. {task.get('title')}"
                        for task in self.project_subtasks
                    ],
                    "",
                    "Подзадачи отображаются в дереве под этапом 7.",
                ])

        else:
            section_ids = item.get("sections", [])
            lines = [
                f"ПОДЗАДАЧА {item_id}. {item.get('title', '')}",
                "",
                "ОПИСАНИЕ",
                str(item.get("task", "")).strip(),
                "",
                "РАЗДЕЛЫ MASTER SPEC",
                ", ".join(str(x) for x in section_ids)
                if section_ids else "Привязки не указаны.",
                "",
                "ПОДКЛЮЧЕНИЕ",
                (
                    "Сценарий запуска 7.1 подключён."
                    if item_id == "7.1"
                    else "Сценарий запуска пока не подключён."
                ),
            ]

        self.stage_detail.configure(state="normal")
        self.stage_detail.delete("1.0", "end")
        self.stage_detail.insert("1.0", "\n".join(lines))
        self.stage_detail.configure(state="disabled")

    def _populate_agent_stage_choices(self) -> None:
        values = [
            f"{item.get('id')} — {item.get('title', '')}"
            for item in sorted(
                self.project_stages,
                key=lambda record: int(record.get("id", 0)),
            )
        ]

        self.agent_stage_combo.configure(values=values)

        preferred = next(
            (value for value in values if value.startswith("7 —")),
            values[0] if values else "",
        )
        self.agent_stage_var.set(preferred)
        self._populate_agent_tasks()

    def _on_agent_stage_changed(self, event=None) -> None:
        self._populate_agent_tasks()

    def _populate_agent_tasks(self) -> None:
        self.agent_task_list.delete(0, "end")
        self.agent_task_records = []
        self.selected_agent_task_id = None

        selected_stage = self.agent_stage_var.get().split(" — ", 1)[0].strip()
        stage = next(
            (
                item for item in self.project_stages
                if str(item.get("id")) == selected_stage
            ),
            None,
        )

        if stage is None:
            self.agent_task_title_var.set("Этап не найден")
            self.agent_task_status_var.set("Проверь конфигурацию stages.json.")
            self._set_agent_task_details("")
            self._update_agent_run_button()
            return

        if selected_stage == "7":
            self.agent_task_records = list(self.project_subtasks)
        else:
            self.agent_task_records = [{
                "id": selected_stage,
                "title": stage.get("title", ""),
                "task": stage.get("task", ""),
                "sections": self.project_stage_sections.get(selected_stage, []),
            }]

        for task in self.agent_task_records:
            task_id = str(task.get("id"))
            connected = (
                task_id == "7.1"
                and (ROOT / "run_stage7_subtask.py").is_file()
            )
            marker = "ПОДКЛЮЧЕНО" if connected else "не подключено"

            self.agent_task_list.insert(
                "end",
                f"{task_id} · {task.get('title', '')}  [{marker}]",
            )

        if self.agent_task_records:
            self.agent_task_list.selection_set(0)
            self.agent_task_list.activate(0)
            self._on_agent_task_selected()

        else:
            self.agent_task_title_var.set("Нет задач")
            self.agent_task_status_var.set("Для выбранного этапа задачи не найдены.")
            self._set_agent_task_details("")
            self._update_agent_run_button()

    def _on_agent_task_selected(self, event=None) -> None:
        selection = self.agent_task_list.curselection()
        if not selection:
            return

        index = selection[0]
        if index >= len(self.agent_task_records):
            return

        task = self.agent_task_records[index]
        task_id = str(task.get("id"))
        self.selected_agent_task_id = task_id

        connected = (
            task_id == "7.1"
            and (ROOT / "run_stage7_subtask.py").is_file()
        )

        if connected:
            status = "СЦЕНАРИЙ ПОДКЛЮЧЁН · запускатель найден"
            result = RESULTS / "07-public-pages.md"
            if result.is_file():
                status += "\nРезультат существует: results/07-public-pages.md"
                status += "\nСостояние документа: черновик, требуется проверка владельца."
        else:
            status = "СЦЕНАРИЙ НЕ ПОДКЛЮЧЁН · запуск пока недоступен"

        self.agent_task_title_var.set(
            f"{task_id} — {task.get('title', '')}"
        )
        self.agent_task_status_var.set(status)

        section_ids = task.get(
            "sections",
            self.project_stage_sections.get(task_id, []),
        )

        details = [
            "ОПИСАНИЕ ЗАДАЧИ",
            str(task.get("task", "")).strip(),
            "",
            "РАЗДЕЛЫ MASTER SPEC",
            ", ".join(str(x) for x in section_ids)
            if section_ids else "Привязки не указаны.",
            "",
            "СТАТУС ЗАПУСКА",
            (
                "Подключён контролируемый запускатель run_stage7_subtask.py."
                if connected else
                "Запускатель для этой задачи ещё не подключён."
            ),
        ]

        self._set_agent_task_details("\n".join(details))
        self._update_agent_run_button()

    def _set_agent_task_details(self, text: str) -> None:
        self.agent_task_details.configure(state="normal")
        self.agent_task_details.delete("1.0", "end")
        self.agent_task_details.insert("1.0", text)
        self.agent_task_details.configure(state="disabled")

    def _update_agent_run_button(self) -> None:
        task_id = getattr(self, "selected_agent_task_id", None)
        connected = (
            task_id == "7.1"
            and (ROOT / "run_stage7_subtask.py").is_file()
        )

        if connected:
            self.run_button.configure(
                text="▶ Запустить подзадачу 7.1",
                state="disabled" if getattr(self, "busy", False) else "normal",
            )
        else:
            self.run_button.configure(
                text="Сценарий запуска не подключён",
                state="disabled",
            )

    def run_selected_task(self) -> None:
        task_id = getattr(self, "selected_agent_task_id", None)

        if task_id == "7.1":
            self.run_public_pages()
            return

        messagebox.showinfo(
            "Сценарий ещё не подключён",
            "Эта задача уже есть в конфигурации проекта, "
            "но её контролируемый запуск ещё не подготовлен.",
        )

    def run_public_pages(self) -> None:
        if self.busy:
            messagebox.showinfo("Задача выполняется", "Дождись завершения текущего задания.")
            return

        if not messagebox.askyesno(
            "Запустить подзадачу 7.1?",
            "Будет запущен контролируемый план тестирования публичных страниц.\n\n"
            "Существующий results/07-public-pages.md будет заменён только после успешной проверки всех шести частей.\n\nПродолжить?",
        ):
            return

        if server_is_healthy():
            self._launch_stage71()
        else:
            self.log("AI-сервер не отвечает. Запускаем сервер перед заданием.")
            self.start_server(on_ready=self._launch_stage71)

    def _launch_stage71(self) -> None:
        if self.busy:
            return
        runner = ROOT / "run_stage7_subtask.py"
        if not runner.exists():
            messagebox.showerror("Не найден запускатель", str(runner))
            return

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        command = [str(PYTHON), str(runner), "7.1"]
        self.busy = True
        self.run_button.configure(state="disabled")
        self.log("Запуск контролируемой подзадачи 7.1.")

        self.task_thread = threading.Thread(
            target=self._task_worker,
            args=(command, env),
            daemon=True,
        )
        self.task_thread.start()

    def _task_worker(self, command: list[str], env: dict[str, str]) -> None:
        try:
            process = subprocess.Popen(
                command,
                cwd=ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            self.task_process = process
            assert process.stdout is not None
            for line in process.stdout:
                self.log(line.rstrip("\n"))
            return_code = process.wait()
            self.root.after(0, self._task_finished, return_code)
        except OSError as error:
            self.log(f"Не удалось выполнить подзадачу: {error}")
            self.root.after(0, self._task_finished, 1)

    def _task_finished(self, return_code: int) -> None:
        self.busy = False
        self.task_process = None
        self._update_agent_run_button()
        if return_code == 0:
            self.log("Подзадача 7.1 завершилась без ошибки процесса. Проверь документ перед утверждением.")
            messagebox.showinfo(
                "Задание завершено",
                "Запускатель завершился успешно. Открой results/07-public-pages.md и проверь содержание перед утверждением.",
            )
        else:
            self.log(f"Подзадача 7.1 завершилась с кодом {return_code}. Существующий документ не должен быть заменён.")
            messagebox.showwarning(
                "Задание не завершено",
                "Запускатель сообщил об ошибке. Проверь журнал. Существующий результат сохранён, если финальная проверка не прошла.",
            )

    def on_close(self) -> None:
        if self.busy:
            messagebox.showinfo(
                "Задание ещё выполняется",
                "Оставь панель открытой до завершения подзадачи: окно принимает журнал работы и отслеживает результат. "
                "AI-сервер продолжит работать независимо от панели.",
            )
            return
        self.stop_terminal()
        self.root.destroy()


def main() -> None:
    if not PYTHON.exists():
        raise SystemExit(f"Не найден Python окружения: {PYTHON}")
    LOGS.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    ControlCenter(root)
    root.mainloop()


if __name__ == "__main__":
    main()
