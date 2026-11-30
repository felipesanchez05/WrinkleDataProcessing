# -*- coding: utf-8 -*-
"""
Created on Tue Jun 30 11:21:25 2026

@author: felsa
"""
import json
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ProfileFitting import piecewise_wrinkle, PARAM_NAMES


def load_entry(results_path, fit_index):
    """
    Loads the results entry at position fit_index in the JSON results list.
    This is the entry's position in the (possibly filtered/pruned) results file,
    NOT the original data-matrix row index - that is read from the entry itself.
    """
    with open(results_path, 'r') as f:
        results = json.load(f)

    if not (0 <= fit_index < len(results)):
        raise ValueError(
            f"fit_index={fit_index} out of range for {results_path}, "
            f"which has {len(results)} entries (valid range: 0 to {len(results) - 1})."
        )

    entry = results[fit_index]
    for required in ('row_index', 'params', 'pixel_width'):
        if required not in entry:
            raise ValueError(
                f"Entry at fit_index={fit_index} has no '{required}' field. "
                f"{results_path} may have been written by an older version of "
                "the fitting code that didn't record it."
            )
    return entry


def plot_profile_fit(results_path, data_path, fit_index, save_dir=None):
    entry = load_entry(results_path, fit_index)
    row_index = entry['row_index']

    data = np.loadtxt(data_path)
    row = data[row_index]
    x_values = np.arange(row.size) * entry['pixel_width']

    popt = [entry['params'][name] for name in PARAM_NAMES]
    yfit = piecewise_wrinkle(x_values, *popt)

    if save_dir:
        save_dir = Path(save_dir)
        save_dir.mkdir(parents=True, exist_ok=True)

    #plot 1: raw profile alone
    plt.figure()
    plt.plot(x_values, row, 'b-')
    plt.xlabel('Position (m)')
    plt.ylabel('Height (m)')
    plt.title(f'Profile at row {row_index} (fit index {fit_index})')
    if save_dir:
        plt.savefig(save_dir / f'row{row_index}_profile.png')

    #plot 2: raw profile with fitted curve overlaid
    plt.figure()
    plt.plot(x_values, row, 'b-', label='Profile')
    plt.plot(x_values, yfit, 'r--', label=f"Fit (R2={entry['R2']:.3f})")
    plt.xlabel('Position (m)')
    plt.ylabel('Height (m)')
    plt.title(f'Fitted curve at row {row_index} (fit index {fit_index})')
    plt.legend()
    if save_dir:
        plt.savefig(save_dir / f'row{row_index}_fit.png')

    if not save_dir:
        plt.show()
    else:
        plt.close('all')


def browse_results_file():
    path = filedialog.askopenfilename(title="Select results file", filetypes=[("JSON files", "*.json"), ("All files", "*.*")])
    if path:
        results_path_var.set(path)


def browse_data_file():
    path = filedialog.askopenfilename(title="Select data matrix file", filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
    if path:
        data_path_var.set(path)


def browse_save_dir():
    path = filedialog.askdirectory(title="Select save folder")
    if path:
        save_dir_var.set(path)


def run():
    results_path = results_path_var.get()
    data_path = data_path_var.get()

    if not results_path:
        messagebox.showerror("Missing input", "Please select a results file.")
        return
    if not data_path:
        messagebox.showerror("Missing input", "Please select a data matrix file.")
        return
    try:
        fit_index = int(index_var.get())
    except ValueError:
        messagebox.showerror("Invalid input", "Fit index must be an integer.")
        return

    save_dir = save_dir_var.get().strip() or None

    try:
        plot_profile_fit(results_path, data_path, fit_index, save_dir=save_dir)
    except Exception as exc:
        messagebox.showerror("Plotting failed", str(exc))
        return

    if save_dir:
        messagebox.showinfo("Done", f"Plots saved to {save_dir}")


if __name__ == '__main__':
    root = tk.Tk()
    root.title("Plot Profile Fit")

    results_path_var = tk.StringVar()
    data_path_var = tk.StringVar()
    index_var = tk.StringVar(value="0")
    save_dir_var = tk.StringVar()

    tk.Label(root, text="Results file (.json):").grid(row=0, column=0, sticky='e', padx=5, pady=5)
    tk.Entry(root, textvariable=results_path_var, width=50, state='readonly').grid(row=0, column=1, padx=5, pady=5)
    tk.Button(root, text="Browse...", command=browse_results_file).grid(row=0, column=2, padx=5, pady=5)

    tk.Label(root, text="Data matrix file (.txt):").grid(row=1, column=0, sticky='e', padx=5, pady=5)
    tk.Entry(root, textvariable=data_path_var, width=50, state='readonly').grid(row=1, column=1, padx=5, pady=5)
    tk.Button(root, text="Browse...", command=browse_data_file).grid(row=1, column=2, padx=5, pady=5)

    tk.Label(root, text="Fit index (position in results JSON):").grid(row=2, column=0, sticky='e', padx=5, pady=5)
    tk.Entry(root, textvariable=index_var, width=15).grid(row=2, column=1, sticky='w', padx=5, pady=5)

    tk.Label(root, text="Save folder (optional):").grid(row=3, column=0, sticky='e', padx=5, pady=5)
    tk.Entry(root, textvariable=save_dir_var, width=50, state='readonly').grid(row=3, column=1, padx=5, pady=5)
    tk.Button(root, text="Browse...", command=browse_save_dir).grid(row=3, column=2, padx=5, pady=5)

    tk.Button(root, text="Plot", command=run).grid(row=4, column=0, padx=5, pady=10)

    root.mainloop()
