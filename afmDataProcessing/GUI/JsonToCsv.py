# -*- coding: utf-8 -*-
"""
GUI for compiling the *_fit_results.json / *_fit_pruned.json files written by the
processing GUI into a single CSV file.

Two output modes:
  - All rows:          every fitted profile from every selected file, one CSV row each
  - Summary per file:  one CSV row per file with count, mean and std of each value
"""
import csv
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

import numpy as np

KNOWN_FIELDS = ['A', 'wavelength', 'Adhesion energy', 'R2']  # keys written by WrinkleProcessing/FractureMechanics
SUFFIXES = {'_fit_results': 'results', '_fit_pruned': 'pruned'}

selected_files = []  # list of Path objects, in the order shown in the listbox


def describe_file(path):
    """Returns (sample name, kind) from a file name like 72flake1_fit_pruned.json"""
    stem = path.stem
    for suffix, kind in SUFFIXES.items():
        if stem.endswith(suffix):
            return stem[:-len(suffix)], kind
    return stem, ''


def load_rows(path):
    with open(path, 'r') as f:
        data = json.load(f)
    if isinstance(data, dict):  # tolerate a single result object
        data = [data]
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise ValueError("expected a list of result objects")
    return data


def ordered_fields(all_rows):
    """Known fields first (in their usual order), then any extra keys found in the files"""
    fields = [k for k in KNOWN_FIELDS if any(k in r for r in all_rows)]
    for r in all_rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    return fields


def compile_csv(files, out_path, mode):
    loaded = []  # (path, rows)
    errors = []
    for path in files:
        try:
            loaded.append((path, load_rows(path)))
        except (OSError, ValueError) as e:
            errors.append(f"{path.name}: {e}")

    if not loaded:
        raise ValueError("None of the selected files could be read.\n\n" + "\n".join(errors))

    fields = ordered_fields([r for _, rows in loaded for r in rows])

    with open(out_path, 'w', newline='') as f:
        writer = csv.writer(f)
        if mode == 'rows':
            writer.writerow(['Sample', 'Type', 'Source file', 'Profile #'] + fields)
            for path, rows in loaded:
                sample, kind = describe_file(path)
                for i, r in enumerate(rows, start=1):
                    writer.writerow([sample, kind, str(path), i] + [r.get(k, '') for k in fields])
        else:
            header = ['Sample', 'Type', 'Source file', 'N']
            for k in fields:
                header += [f'Mean {k}', f'Std {k}']
            writer.writerow(header)
            for path, rows in loaded:
                sample, kind = describe_file(path)
                line = [sample, kind, str(path), len(rows)]
                for k in fields:
                    values = [r[k] for r in rows if isinstance(r.get(k), (int, float))]
                    if values:
                        line += [np.mean(values), np.std(values)]
                    else:
                        line += ['', '']
                writer.writerow(line)

    return len(loaded), errors


# ---------------------------------------------------------------- GUI callbacks

def refresh_listbox():
    file_listbox.delete(0, tk.END)
    for p in selected_files:
        file_listbox.insert(tk.END, str(p))
    count_var.set(f"{len(selected_files)} file(s) selected")


def add_files():
    paths = filedialog.askopenfilenames(
        title="Select results JSON files",
        filetypes=[("Results JSON", "*_fit_results.json *_fit_pruned.json"),
                   ("JSON files", "*.json"),
                   ("All files", "*.*")])
    for p in paths:
        p = Path(p)
        if p not in selected_files:
            selected_files.append(p)
    refresh_listbox()


def add_folder():
    folder = filedialog.askdirectory(title="Select folder to search (includes subfolders)")
    if not folder:
        return
    patterns = []
    if include_results_var.get():
        patterns.append('*_fit_results.json')
    if include_pruned_var.get():
        patterns.append('*_fit_pruned.json')
    if not patterns:
        messagebox.showwarning("Nothing to add", "Tick at least one of 'fit_results' or 'fit_pruned'.")
        return
    found = sorted({p for pat in patterns for p in Path(folder).rglob(pat)})
    added = 0
    for p in found:
        if p not in selected_files:
            selected_files.append(p)
            added += 1
    refresh_listbox()
    if added == 0:
        messagebox.showinfo("No files added", "No new matching JSON files were found in that folder.")


def remove_selected():
    for i in reversed(file_listbox.curselection()):
        del selected_files[i]
    refresh_listbox()


def clear_files():
    selected_files.clear()
    refresh_listbox()


def export_csv():
    if not selected_files:
        messagebox.showwarning("No files", "Add at least one JSON file first.")
        return
    out = filedialog.asksaveasfilename(
        title="Save compiled CSV",
        defaultextension=".csv",
        initialfile="compiled_results.csv",
        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
    if not out:
        return
    try:
        n_ok, errors = compile_csv(selected_files, Path(out), mode_var.get())
    except (OSError, ValueError) as e:
        messagebox.showerror("Export failed", str(e))
        return
    msg = f"Compiled {n_ok} file(s) into:\n{out}"
    if errors:
        msg += "\n\nSkipped:\n" + "\n".join(errors)
        messagebox.showwarning("Export finished with warnings", msg)
    else:
        messagebox.showinfo("Export complete", msg)


# ---------------------------------------------------------------- layout

root = tk.Tk()
root.title("Compile Results JSON to CSV")
root.geometry("760x460")
root.minsize(520, 340)

main = ttk.Frame(root, padding=10)
main.pack(fill=tk.BOTH, expand=True)

# file buttons
btn_row = ttk.Frame(main)
btn_row.pack(fill=tk.X)
ttk.Button(btn_row, text="Add files...", command=add_files).pack(side=tk.LEFT)
ttk.Button(btn_row, text="Add folder...", command=add_folder).pack(side=tk.LEFT, padx=(6, 0))
ttk.Button(btn_row, text="Remove selected", command=remove_selected).pack(side=tk.LEFT, padx=(6, 0))
ttk.Button(btn_row, text="Clear", command=clear_files).pack(side=tk.LEFT, padx=(6, 0))

include_results_var = tk.BooleanVar(value=True)
include_pruned_var = tk.BooleanVar(value=False)
ttk.Label(btn_row, text="Folder search includes:").pack(side=tk.LEFT, padx=(16, 4))
ttk.Checkbutton(btn_row, text="fit_results", variable=include_results_var).pack(side=tk.LEFT)
ttk.Checkbutton(btn_row, text="fit_pruned", variable=include_pruned_var).pack(side=tk.LEFT)

# file list
list_frame = ttk.Frame(main)
list_frame.pack(fill=tk.BOTH, expand=True, pady=8)
file_listbox = tk.Listbox(list_frame, selectmode=tk.EXTENDED)
yscroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=file_listbox.yview)
xscroll = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=file_listbox.xview)
file_listbox.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
file_listbox.grid(row=0, column=0, sticky='nsew')
yscroll.grid(row=0, column=1, sticky='ns')
xscroll.grid(row=1, column=0, sticky='ew')
list_frame.rowconfigure(0, weight=1)
list_frame.columnconfigure(0, weight=1)
file_listbox.bind('<Delete>', lambda e: remove_selected())

count_var = tk.StringVar(value="0 file(s) selected")
ttk.Label(main, textvariable=count_var).pack(anchor=tk.W)

# output options
opts = ttk.LabelFrame(main, text="CSV layout", padding=6)
opts.pack(fill=tk.X, pady=(8, 0))
mode_var = tk.StringVar(value='rows')
ttk.Radiobutton(opts, text="All rows (one row per fitted profile)", variable=mode_var, value='rows').pack(anchor=tk.W)
ttk.Radiobutton(opts, text="Summary (one row per file: N, mean and std of each value)", variable=mode_var, value='summary').pack(anchor=tk.W)

ttk.Button(main, text="Export CSV...", command=export_csv).pack(anchor=tk.E, pady=(10, 0))

if __name__ == '__main__':
    root.mainloop()
