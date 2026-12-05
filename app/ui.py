"""Tkinter presentation layer. No collection tools are launched here."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from datetime import date
import os
from app.database import Registry
from app.package import build, safe_name, ROOT

def main():
    app = tk.Tk()
    app.title("Digital Preservation Utilities — Administrative preparation only")
    app.geometry("900x720")
    registry = Registry(Path(os.environ.get("LOCALAPPDATA",Path.home()))/"DigitalPreservationAdmin"/"registry.sqlite3")
    case = tk.StringVar(value=registry.get("last_case"))
    selected = [None]
    frame = ttk.Frame(app,padding=15)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Select and confirm case").pack(anchor="w")
    combo = ttk.Combobox(frame,textvariable=case)
    combo.pack(fill="x")
    def choices(*_):
        combo["values"] = [f"{n} — {s}" for n,s in registry.cases() if case.get().lower() in f"{n} — {s}".lower()]
    case.trace_add("write",choices)
    choices()
    def add():
        n = simpledialog.askstring("New case","Case number",parent=app)
        s = simpledialog.askstring("New case","Case name",parent=app) if n else None
        if not n or not s: return
        try:
            registry.add_case(safe_name(n),safe_name(s))
            case.set(f"{n} — {s}")
        except Exception as e: messagebox.showerror("Cannot add case",str(e))
    ttk.Button(frame,text="New case",command=add).pack(anchor="w")
    active = ttk.Label(frame,text="No confirmed case")
    active.pack(anchor="w")
    def confirm():
        selected[0] = next(((n,s) for n,s in registry.cases() if case.get()==f"{n} — {s}"),None)
        if selected[0]:
            registry.set("last_case",case.get())
            active.config(text="Active: "+case.get())
            refresh()
        else: messagebox.showerror("Case","Select an existing case.")
    ttk.Button(frame,text="Confirm case",command=confirm).pack(anchor="w")
    fields = {}
    for label,default in [("Target URL",""),("Description",""),("Scope",""),("Planned date",date.today().isoformat()),("Investigator",registry.get("investigator")),("SOP",registry.get("sop","1.0")),("Output",registry.get("output"))]:
        ttk.Label(frame,text=label).pack(anchor="w")
        fields[label]=tk.StringVar(value=default)
        ttk.Entry(frame,textvariable=fields[label]).pack(fill="x")
    def browse():
        path=filedialog.askdirectory()
        if path: fields["Output"].set(path)
    ttk.Button(frame,text="Browse output",command=browse).pack(anchor="w")
    output=tk.Text(frame,height=9,wrap="word")
    def refresh():
        output.delete("1.0","end")
        if selected[0]:
            for row in registry.rows(selected[0][0]):
                output.insert("end",f"{row[0]:03d} | {row[1]} | {row[2]}\n")
    def prepare():
        if not selected[0] or case.get()!=f"{selected[0][0]} — {selected[0][1]}":
            return messagebox.showerror("Case","Confirm the active case first.")
        values={k:v.get().strip() for k,v in fields.items()}
        number=None
        n,s=selected[0]
        try:
            if not all(values.values()): raise ValueError("Complete all preparation fields.")
            if not values["Target URL"].startswith(("https://","http://")): raise ValueError("Enter an HTTP(S) URL.")
            safe_name(values["Description"])
            date.fromisoformat(values["Planned date"])
            number=registry.reserve(n,values["Target URL"],values["Description"],values["Scope"])
            path=build(values["Output"],n,s,number,values["Target URL"],values["Description"],values["Scope"],values["Planned date"],values["Investigator"],values["SOP"])
            registry.status(n,number,"Prepared",str(path))
            for key in ("Investigator","SOP","Output"): registry.set(key.lower(),values[key])
            refresh()
            quoted=str(path).replace("'","''")
            output.insert("end",f"\nZIP: {path}\n\nGet-FileHash -Algorithm SHA256 -LiteralPath '{quoted}'\n\nOutlook: Case {n}; Acquisition {number:03d}; ZIP {path.name}; SHA-256: [paste result]\n")
        except Exception as e:
            if number is not None: registry.status(n,number,"Preparation failed")
            messagebox.showerror("Preparation failed",str(e))
    ttk.Button(frame,text="Prepare ZIP",command=prepare).pack(anchor="w")
    def update_status():
        if not selected[0]: return
        number=simpledialog.askinteger("Acquisition","Acquisition number",parent=app)
        if number is None: return
        if number not in [r[0] for r in registry.rows(selected[0][0])]: return
        status=simpledialog.askstring("Status","Enter Collected, Archived or Cancelled",parent=app)
        if status in ("Collected","Archived","Cancelled"):
            registry.status(selected[0][0],number,status)
            refresh()
    ttk.Button(frame,text="Update administrative status",command=update_status).pack(anchor="w")
    output.pack(fill="both",expand=True)
    app.mainloop()
