import tkinter as tk
from tkinter import messagebox
import ctypes
import os

# Load the DLL
dll_path = r"C:\Users\dell\OneDrive\Desktop\dsa\hospital.dll"
hospital = ctypes.CDLL(dll_path)

hospital.registerPatient.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p]
hospital.registerPatient.restype = None

hospital.getQueue.argtypes = [ctypes.c_char_p]
hospital.getQueue.restype = ctypes.c_char_p

hospital.processNextPatient.argtypes = [ctypes.c_char_p]
hospital.processNextPatient.restype = ctypes.c_char_p

# Load departments from symptoms.txt
def load_departments(filename="symptoms.txt"):
    departments = set()
    if os.path.exists(filename):
        with open(filename, "r") as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) >= 2:
                    departments.add(parts[1].strip())
    departments.add("General Medicine")
    return sorted(departments)

departments = load_departments()

# GUI setup
root = tk.Tk()
root.title("Hospital Management System")
root.state("zoomed")

# Top input section
top_frame = tk.Frame(root, padx=20, pady=10)
top_frame.pack(fill="x")

tk.Label(top_frame, text="Patient Name:", font=("Arial", 12)).grid(row=0, column=0, sticky="e")
name_entry = tk.Entry(top_frame, font=("Arial", 12), width=30)
name_entry.grid(row=0, column=1, padx=10)

tk.Label(top_frame, text="Age:", font=("Arial", 12)).grid(row=1, column=0, sticky="e")
age_entry = tk.Entry(top_frame, font=("Arial", 12), width=30)
age_entry.grid(row=1, column=1, padx=10)

tk.Label(top_frame, text="Symptoms:", font=("Arial", 12)).grid(row=2, column=0, sticky="e")
symptoms_entry = tk.Entry(top_frame, font=("Arial", 12), width=30)
symptoms_entry.grid(row=2, column=1, padx=10)

tk.Button(top_frame, text="Register Patient", font=("Arial", 12, "bold"), command=lambda: safe_register()).grid(row=3, column=1, pady=10)

tk.Label(top_frame, text="Search:", font=("Arial", 12)).grid(row=4, column=0, sticky="e")
search_entry = tk.Entry(top_frame, font=("Arial", 12), width=30)
search_entry.grid(row=4, column=1, padx=10)

tk.Button(top_frame, text="Search", font=("Arial", 12, "bold"), command=lambda: search_patients(search_entry.get())).grid(row=4, column=2, padx=10)
tk.Button(top_frame, text="Clear Search", font=("Arial", 12), command=lambda: clear_search()).grid(row=4, column=3, padx=10)

# Enter key navigation
name_entry.bind("<Return>", lambda e: age_entry.focus_set())
age_entry.bind("<Return>", lambda e: symptoms_entry.focus_set())
symptoms_entry.bind("<Return>", lambda e: safe_register())
search_entry.bind("<Return>", lambda e: search_patients(search_entry.get()))

queues = {}
processed_labels = {}

def safe_register():
    try:
        register_patient()
    except Exception as ex:
        messagebox.showerror("Error", f"Registration failed:\n{ex}")

def register_patient():
    name = name_entry.get()
    age = age_entry.get()
    symptoms = symptoms_entry.get()

    if not name or not age or not symptoms:
        messagebox.showerror("Error", "Please fill all fields.")
        return

    try:
        age_int = int(age)
    except ValueError:
        messagebox.showerror("Error", "Age must be a number.")
        return

    hospital.registerPatient(name.encode(), age_int, symptoms.encode())
    update_queues()

    name_entry.delete(0, tk.END)
    age_entry.delete(0, tk.END)
    symptoms_entry.delete(0, tk.END)
    name_entry.focus_set()

def process_patient(dept):
    result = hospital.processNextPatient(dept.encode()).decode()
    messagebox.showinfo("Next Patient", result)

    if dept in processed_labels:
        first_line = result.splitlines()[0] if result else ""
        processed_labels[dept].config(text=first_line, fg="blue", font=("Arial", 11, "bold"))

    update_queues()

def make_process_callback(dept_name):
    return lambda: process_patient(dept_name)

def search_patients(keyword):
    keyword = keyword.lower().strip()
    found = False

    for dept, text_widget in queues.items():
        text_widget.tag_remove("highlight", "1.0", tk.END)

        if not keyword:
            continue

        start = "1.0"
        while True:
            pos = text_widget.search(keyword, start, stopindex=tk.END, nocase=True)
            if not pos:
                break
            end = f"{pos}+{len(keyword)}c"
            text_widget.tag_add("highlight", pos, end)
            if not found:
                text_widget.see(pos)
                found = True
            start = end

        text_widget.tag_config("highlight", background="yellow", foreground="black")

def clear_search():
    search_entry.delete(0, tk.END)
    search_patients("")

# Scrollable container for department queues
main_frame = tk.Frame(root)
main_frame.pack(fill="both", expand=True)

canvas = tk.Canvas(main_frame)
scrollbar_y = tk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
scrollable_frame = tk.Frame(canvas)

scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
canvas.configure(yscrollcommand=scrollbar_y.set)

canvas.pack(side="left", fill="both", expand=True)
scrollbar_y.pack(side="right", fill="y")

# Display queues and buttons for each department
for i, dept in enumerate(departments):
    row = i * 3

    tk.Label(scrollable_frame, text=f"{dept} Queue:", font=("Arial", 12, "bold")).grid(row=row, column=0, sticky="nw", padx=10, pady=5)

    text_box = tk.Text(scrollable_frame, height=5, width=80, font=("Arial", 11))
    text_box.grid(row=row, column=1, padx=10)
    queues[dept] = text_box

    process_btn = tk.Button(scrollable_frame, text="Process Patient", font=("Arial", 11, "bold"), width=15, command=make_process_callback(dept))
    process_btn.grid(row=row, column=2, padx=10)

    label = tk.Label(scrollable_frame, text="", fg="blue", font=("Arial", 10))
    label.grid(row=row + 1, column=1, sticky="w", padx=10)
    processed_labels[dept] = label

def update_queues():
    for dept in departments:
        result = hospital.getQueue(dept.encode()).decode()
        queues[dept].delete("1.0", tk.END)

        lines = result.strip().splitlines()
        if not lines:
            queues[dept].insert(tk.END, "No patients in queue.\n", "gray")
            queues[dept].tag_config("gray", foreground="gray")
            processed_labels[dept].config(text="", fg="gray")
            continue

        for line in lines:
            parts = line.split(",")
            if len(parts) == 4:
                name, age, symptoms, priority = parts
                priority = int(priority.strip())

                if priority <= 2:
                    color = "red"
                elif priority == 3:
                    color = "orange"
                else:
                    color = "green"

                display = f"{name} (Age: {age}) - {symptoms} [Priority: {priority}]\n"
                queues[dept].insert(tk.END, display, color)
                queues[dept].tag_config(color, foreground=color)
            else:
                queues[dept].insert(tk.END, line + "\n")

update_queues()
root.mainloop()