import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
import platform

# НАСТРОЙКИ

DANGEROUS_PORTS = {
    21: ("FTP", "Средний"),
    22: ("SSH", "Средний"),
    23: ("TELNET", "Высокий"),
    25: ("SMTP", "Средний"),
    53: ("DNS", "Средний"),
    80: ("HTTP", "Средний"),
    110: ("POP3", "Средний"),
    135: ("RPC", "Высокий"),
    139: ("NetBIOS", "Высокий"),
    443: ("HTTPS", "Низкий"),
    445: ("SMB", "Высокий"),
    3389: ("RDP", "Высокий"),
    5985: ("WinRM", "Высокий"),
    5986: ("WinRM HTTPS", "Высокий"),
    1433: ("MSSQL", "Высокий"),
    3306: ("MySQL", "Высокий"),
    5432: ("PostgreSQL", "Высокий"),
    5900: ("VNC", "Высокий"),
    8080: ("HTTP-ALT", "Средний")
}

RISK_COLOR = {
    "Высокий": "#FF6666",
    "Средний": "#FFD966",
    "Низкий": "#99FF99"
}

# СИСТЕМНЫЕ ФУНКЦИИ

def run(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        return ""

def get_process_name(pid):
    output = run(f'tasklist /FI "PID eq {pid}"')
    for line in output.splitlines():
        if ".exe" in line.lower():
            return line.split()[0]
    return "SYSTEM"

def get_open_ports():
    output = run("netstat -ano | findstr LISTENING")
    ports = {}
    for line in output.splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        local = parts[1]
        pid = parts[-1]
        if ":" not in local:
            continue
        try:
            port = int(local.split(":")[-1])
            ports[port] = pid
        except ValueError:
            pass
    return ports

def get_my_ip():
    output = run("ipconfig")
    ips = []
    for line in output.splitlines():
        if "IPv4" in line:
            ips.append(line.split(":")[-1].strip())
    if ips:
        messagebox.showinfo("IP-адрес", "Обнаруженные IPv4 адреса:\n\n" + "\n".join(ips))
    else:
        messagebox.showwarning("IP-адрес", "Не удалось определить IP-адрес")

def get_os_info():
    """Возвращает название и разрядность ОС"""
    os_name = platform.system()
    os_version = platform.version()
    os_release = platform.release()
    arch = platform.architecture()[0]
    return f"{os_name} {os_release} ({arch})"

# СКАНИРОВАНИЕ

def scan_ports():
    scan_btn.config(state="disabled")
    all_table.delete(*all_table.get_children())
    danger_table.delete(*danger_table.get_children())
    all_data.clear()

    target_ip = ip_entry.get().strip()
    if not target_ip:
        messagebox.showwarning("Ошибка", "Введите IP адрес")
        scan_btn.config(state="normal")
        return

    ports = get_open_ports()
    for port, pid in sorted(ports.items()):
        process = get_process_name(pid)
        service, risk = DANGEROUS_PORTS.get(port, ("Пользовательский", "Низкий"))
        status = "⚠ Опасный" if risk != "Низкий" else "✔ Безопасный"
        tag = "high" if risk == "Высокий" else "medium" if risk == "Средний" else "low"

        row = (port, pid, process, service, risk, status)
        all_data.append(row)

        all_table.insert("", "end", values=row[:-1], tags=(tag,))
        if port in DANGEROUS_PORTS:
            danger_table.insert("", "end", values=row[:-1], tags=(tag,))

    status_label.config(
        text=f"Последнее сканирование: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}"
    )
    scan_btn.config(state="normal")

# ЭКСПОРТ HTML

def export_html():
    if not all_data:
        messagebox.showwarning("Экспорт", "Нет данных для экспорта")
        return
    file_path = filedialog.asksaveasfilename(defaultextension=".html",
                                             filetypes=[("HTML файлы", "*.html")])
    if not file_path:
        return

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>Аудит открытых портов Windows</title>
<style>
body {{ font-family: Arial; background: #f8f8f8; }}
table {{ border-collapse: collapse; width: 100%; background: white; }}
th, td {{ border: 1px solid #ccc; padding: 8px; text-align: center; }}
th {{ background: #00529B; color: white; }}
tr:nth-child(even) {{ background: #f2f2f2; }}
</style>
</head>
<body>

<h2>Отчёт аудита открытых портов Windows</h2>
<p>IP: {ip_entry.get().strip()} | ОС: {get_os_info()} | Дата: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}</p>

<table>
<tr>
<th>Порт</th>
<th>PID</th>
<th>Процесс</th>
<th>Сервис</th>
<th>Уровень риска</th>
<th>Статус</th>
</tr>
""")
        for port, pid, process, service, risk, status in all_data:
            color = RISK_COLOR.get(risk, "#FFFFFF")
            f.write(f"<tr style='background-color:{color}'><td>{port}</td><td>{pid}</td>"
                    f"<td>{process}</td><td>{service}</td><td>{risk}</td><td>{status}</td></tr>")

        f.write("</table></body></html>")

    messagebox.showinfo("Экспорт", f"HTML-отчёт сохранён:\n{file_path}")

# GUI

root = tk.Tk()
root.title("Аудит безопасности Windows")
root.geometry("1000x730")

tk.Label(root, text="Аудит открытых портов Windows",
         font=("Segoe UI", 18, "bold")).pack(pady=10)

os_label = tk.Label(root, text=f"Установленная ОС: {get_os_info()}", font=("Segoe UI", 12))
os_label.pack(pady=5)

ip_frame = tk.Frame(root)
ip_frame.pack(pady=5)
tk.Label(ip_frame, text="IP:").pack(side="left", padx=5)
ip_entry = tk.Entry(ip_frame, width=25)
ip_entry.pack(side="left")

btn_frame = tk.Frame(root)
btn_frame.pack(pady=10)
scan_btn = tk.Button(btn_frame, text="🔍 Сканировать порты", font=("Segoe UI", 12), command=scan_ports)
scan_btn.grid(row=0, column=0, padx=5)
tk.Button(btn_frame, text="🌐 Экспорт HTML", font=("Segoe UI", 12), command=export_html).grid(row=0, column=1, padx=5)
tk.Button(btn_frame, text="🌍 Определить мой IP", font=("Segoe UI", 12), command=get_my_ip).grid(row=0, column=2, padx=5)

tabs = ttk.Notebook(root)
tabs.pack(expand=True, fill="both", padx=10, pady=10)

columns = ("Порт", "PID", "Процесс", "Сервис", "Уровень риска")

frame_all = ttk.Frame(tabs)
tabs.add(frame_all, text="Все порты")
all_table = ttk.Treeview(frame_all, columns=columns, show="headings", height=20)
for col in columns:
    all_table.heading(col, text=col)
    all_table.column(col, anchor="center")
all_table.pack(expand=True, fill="both", padx=5, pady=5)

frame_danger = ttk.Frame(tabs)
tabs.add(frame_danger, text="⚠ Опасные порты")
danger_table = ttk.Treeview(frame_danger, columns=columns, show="headings", height=20)
for col in columns:
    danger_table.heading(col, text=col)
    danger_table.column(col, anchor="center")
danger_table.pack(expand=True, fill="both", padx=5, pady=5)

for table in (all_table, danger_table):
    table.tag_configure("high", background="#FF6666")
    table.tag_configure("medium", background="#FFD966")
    table.tag_configure("low", background="#99FF99")

status_label = tk.Label(root, text="Введите IP и нажмите «Сканировать»", font=("Segoe UI", 10))
status_label.pack(pady=5)

all_data = []

root.mainloop()
