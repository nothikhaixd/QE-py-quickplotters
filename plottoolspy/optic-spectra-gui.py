#!/usr/bin/env python3
"""
QE Turbo_Spectrum Optical Spectra Plotter
Updated: X-axis limits, single-toggle quantity mode, Y-axis zoom, dynamic labels, and reset.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import os
import regex as re
from dataclasses import dataclass, field
from typing import Optional, Dict, Tuple
import warnings

warnings.filterwarnings("ignore")  # Suppress minor numpy/matplotlib warnings

# Physical Constants
HC_EV_NM = 1239.84193
C_CM_S = 2.99792458e10
HBAR_EV_S = 6.582119569e-16
SQRT2 = np.sqrt(2.0)

@dataclass
class ChiComponent:
    name: str
    energy: np.ndarray
    re_chi: np.ndarray
    im_chi: np.ndarray

@dataclass
class Dataset:
    chi_file: str = ""
    s_file: str = ""
    label: str = ""
    visible: bool = True
    chi_components: Dict[str, ChiComponent] = field(default_factory=dict)
    s_energy: Optional[np.ndarray] = None
    s_strength: Optional[np.ndarray] = None
    col1_energy: Optional[np.ndarray] = None
    col2_re: Optional[np.ndarray] = None
    col3_im: Optional[np.ndarray] = None
    col4_osc: Optional[np.ndarray] = None
    col5_abs: Optional[np.ndarray] = None
    col6_wavelength: Optional[np.ndarray] = None
    _vis_var: Optional[tk.BooleanVar] = None
    _label_var: Optional[tk.StringVar] = None

class QESpectrumParser:
    @staticmethod
    def parse_chi_file(filepath):
        components = {}
        energy_list = []
        with open(filepath, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'): continue
                match = re.match(r'chi_(\d+)_(\d+)\s*=\s*(.*)', line)
                if match:
                    i, j, values_str = match.groups()
                    values = values_str.split()
                    if len(values) >= 3:
                        try:
                            energy = float(values[0])
                            re_chi = float(values[1])
                            im_chi = float(values[2])
                            comp_name = f"chi_{i}_{j}"
                            if comp_name not in components:
                                components[comp_name] = {"energy": [], "re_chi": [], "im_chi": []}
                            components[comp_name]["energy"].append(energy)
                            components[comp_name]["re_chi"].append(re_chi)
                            components[comp_name]["im_chi"].append(im_chi)
                            if i == j: energy_list.append(energy)
                        except ValueError: continue
        chi_objects = {}
        for name, data in components.items():
            chi_objects[name] = ChiComponent(
                name=name,
                energy=np.array(data["energy"]),
                re_chi=np.array(data["re_chi"]),
                im_chi=np.array(data["im_chi"])
            )
        return chi_objects, np.array(energy_list) if energy_list else None

    @staticmethod
    def parse_s_file(filepath):
        energy, strength = [], []
        with open(filepath, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'): continue
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        energy.append(float(parts[0]))
                        strength.append(float(parts[1]))
                    except ValueError: continue
        return np.array(energy), np.array(strength)

class SpectrumPlotterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("QE Turbo_Spectrum Optical Spectra Plotter")
        self.root.geometry("1400x900")
        self.datasets = []
        self.current_x_axis = "eV"
        self.active_quantity = "re_chi"
        self.y_scale = 1.0
        
        # Global X-Shift Variables
        self.global_shift_ev = tk.DoubleVar(value=0.0)
        self.global_shift_nm = tk.DoubleVar(value=0.0)
        self.global_shift_ev.trace_add('write', lambda *a: self._update_plot())
        self.global_shift_nm.trace_add('write', lambda *a: self._update_plot())
        
        self._setup_ui()
        self._update_plot()
        
    def _setup_ui(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Left Panel
        left_frame = ttk.LabelFrame(main_frame, text="Controls", width=380)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 5))
        left_frame.pack_propagate(False)
        
        # Dataset List
        list_container = ttk.Frame(left_frame)
        list_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        canvas = tk.Canvas(list_container)
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=canvas.yview)
        self.dataset_frame = ttk.Frame(canvas)
        self.dataset_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.dataset_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Add Buttons
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=2)
        ttk.Button(btn_frame, text="Add Dataset (Chi + S)", command=self._add_dataset).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="Add Chi Only", command=lambda: self._add_dataset(chi_only=True)).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="Add S Only", command=lambda: self._add_dataset(s_only=True)).pack(fill=tk.X, pady=2)
        
        # Plot Settings Frame
        ctrl_frame = ttk.LabelFrame(left_frame, text="Plot Settings")
        ctrl_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # X-Axis Mode
        ttk.Label(ctrl_frame, text="X-Axis Mode:").pack(anchor=tk.W, pady=(2,0))
        self.x_mode_var = tk.StringVar(value="Energy (eV)")
        ttk.Radiobutton(ctrl_frame, text="Energy (eV)", variable=self.x_mode_var, value="Energy (eV)", command=self._on_x_mode_change).pack(anchor=tk.W)
        ttk.Radiobutton(ctrl_frame, text="Wavelength (nm)", variable=self.x_mode_var, value="Wavelength (nm)", command=self._on_x_mode_change).pack(anchor=tk.W)
        
        # X-Axis Limits
        range_frame = ttk.Frame(ctrl_frame)
        range_frame.pack(fill=tk.X, pady=5)
        ttk.Label(range_frame, text="Range Min:").grid(row=0, column=0, padx=(5,2), pady=2, sticky='e')
        self.x_min_var = tk.DoubleVar(value=0.0)
        ttk.Spinbox(range_frame, from_=0, to=10000, increment=0.1, textvariable=self.x_min_var, width=7).grid(row=0, column=1, padx=5, pady=2, sticky='w')
        ttk.Label(range_frame, text="Max:").grid(row=0, column=2, padx=(10,2), pady=2, sticky='e')
        self.x_max_var = tk.DoubleVar(value=8.0)
        ttk.Spinbox(range_frame, from_=0, to=10000, increment=0.1, textvariable=self.x_max_var, width=7).grid(row=0, column=3, padx=5, pady=2, sticky='w')
        self.x_min_var.trace_add('write', lambda *a: self._update_plot())
        self.x_max_var.trace_add('write', lambda *a: self._update_plot())
        
        # Global X-Axis Shifts
        shift_frame = ttk.Frame(ctrl_frame)
        shift_frame.pack(fill=tk.X, pady=5)
        ttk.Label(shift_frame, text="X-Shift (eV):").pack(side=tk.LEFT, padx=(0,2))
        ttk.Spinbox(shift_frame, from_=-100, to=100, increment=0.05, textvariable=self.global_shift_ev, width=8).pack(side=tk.LEFT, padx=2)
        ttk.Label(shift_frame, text="X-Shift (nm):").pack(side=tk.LEFT, padx=(10,2))
        ttk.Spinbox(shift_frame, from_=-1000, to=1000, increment=1.0, textvariable=self.global_shift_nm, width=8).pack(side=tk.LEFT, padx=2)
        
        # Active Quantity (Toggle Mode)
        ttk.Label(ctrl_frame, text="Active Quantity:").pack(anchor=tk.W, pady=(5,0))
        self.quantity_var = tk.StringVar(value="Re(χ)")
        self.quantity_combo = ttk.Combobox(ctrl_frame, textvariable=self.quantity_var, state="readonly")
        self.quantity_combo['values'] = ["Re(χ)", "Im(χ)", "Oscillator Strength", "Absorption"]
        self.quantity_combo.pack(fill=tk.X, pady=2)
        self.quantity_combo.bind("<<ComboboxSelected>>", lambda e: self._on_quantity_change())
        
        # Y-Scale Factor
        y_frame = ttk.Frame(ctrl_frame)
        y_frame.pack(fill=tk.X, pady=5)
        ttk.Label(y_frame, text="Y-Scale Factor (Zoom):").pack(side=tk.LEFT)
        self.y_scale_var = tk.DoubleVar(value=1.0)
        ttk.Spinbox(y_frame, from_=0.01, to=100.0, increment=0.1, textvariable=self.y_scale_var, width=7).pack(side=tk.LEFT, padx=5)
        self.y_scale_var.trace_add('write', lambda *a: self._on_plot_option_change())
        
        # Line Width
        lw_frame = ttk.Frame(ctrl_frame)
        lw_frame.pack(fill=tk.X, pady=2)
        ttk.Label(lw_frame, text="Line Width:").pack(side=tk.LEFT)
        self.lw_var = tk.DoubleVar(value=1.5)
        ttk.Spinbox(lw_frame, from_=0.5, to=5.0, increment=0.5, textvariable=self.lw_var, width=5).pack(side=tk.LEFT, padx=5)
        self.lw_var.trace_add('write', lambda *a: self._update_plot())
        
        # Bottom Buttons
        btn_bottom = ttk.Frame(left_frame)
        btn_bottom.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(btn_bottom, text="Reset All", command=self._reset_all).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,2))
        ttk.Button(btn_bottom, text="Export PNG", command=self._export_png).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2,0))
        
        # Version identity
        ttk.Label(left_frame, text="v0.1 khai | ai-slop by khai", 
            font=("TkDefaultFont", 8, "italic"), foreground="grey").pack(side=tk.BOTTOM, pady=10)
        
        # Right Panel - Plot
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.fig, self.ax = plt.subplots(figsize=(27/2.54, 24/2.54))
        self.fig.tight_layout()
        self.canvas = FigureCanvasTkAgg(self.fig, master=right_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        toolbar = NavigationToolbar2Tk(self.canvas, right_frame)
        toolbar.update()
        
    def _on_x_mode_change(self):
        self.current_x_axis = "eV" if self.x_mode_var.get() == "Energy (eV)" else "wavelength"
        if self.current_x_axis == "eV":
            self.x_min_var.set(0.0)
            self.x_max_var.set(8.0)
        else:
            self.x_min_var.set(230.0)
            self.x_max_var.set(1000.0)
        self._update_plot()
        
    def _on_quantity_change(self):
        q = self.quantity_var.get()
        if q == "Re(χ)": self.active_quantity = "re_chi"
        elif q == "Im(χ)": self.active_quantity = "im_chi"
        elif q == "Oscillator Strength": self.active_quantity = "oscillator"
        elif q == "Absorption": self.active_quantity = "absorption"
        self._update_plot()
        
    def _on_plot_option_change(self, *args):
        self.y_scale = self.y_scale_var.get()
        self._update_plot()
        
    def _add_dataset(self, chi_only=False, s_only=False):
        filepath, s_filepath = "", ""
        if chi_only: filepath = filedialog.askopenfilename(title="Select Chi File", filetypes=[("Text files", "*.txt *.dat *.chi"), ("All files", "*.*")])
        elif s_only: s_filepath = filedialog.askopenfilename(title="Select S File", filetypes=[("Text files", "*.txt *.dat *.s"), ("All files", "*.*")])
        else:
            filepath = filedialog.askopenfilename(title="Select Chi File", filetypes=[("Text files", "*.txt *.dat *.chi"), ("All files", "*.*")])
            if filepath: s_filepath = filedialog.askopenfilename(title="Select S File (optional)", filetypes=[("Text files", "*.txt *.dat *.s"), ("All files", "*.*")])
        if not filepath and not s_filepath: return
            
        dataset = Dataset()
        dataset.label = os.path.splitext(os.path.basename(filepath or s_filepath))[0]
        try:
            if filepath: dataset.chi_components, _ = QESpectrumParser.parse_chi_file(filepath)
            if s_filepath: dataset.s_energy, dataset.s_strength = QESpectrumParser.parse_s_file(s_filepath)
            self._process_columns(dataset)
            self.datasets.append(dataset)
            self._update_dataset_list()
            self._update_plot()
        except Exception as e: messagebox.showerror("Error", f"Failed to load:\n{e}")

    def _process_columns(self, ds):
        chi_en, chi_re, chi_im = self._get_chi_data(ds)
        osc_en, osc_str = ds.s_energy, ds.s_strength
        if chi_en is not None and len(chi_en) > 0:
            base = chi_en
            osc_interp = np.interp(base, osc_en, osc_str) if (osc_en is not None) else np.zeros_like(base)
        elif osc_en is not None and len(osc_en) > 0:
            base = osc_en
            chi_re = np.interp(base, chi_en, chi_re) if chi_en is not None else np.zeros_like(base)
            chi_im = np.interp(base, chi_en, chi_im) if chi_en is not None else np.zeros_like(base)
            osc_interp = osc_str
        else: return
            
        # Store RAW energy/wavelength (global shift applied dynamically during plotting)
        ds.col1_energy = base
        ds.col2_re = chi_re
        ds.col3_im = chi_im
        ds.col4_osc = osc_interp
        ds.col6_wavelength = np.where(base > 0, HC_EV_NM / base, np.nan)
        
        term = np.maximum(np.sqrt(chi_re**2 + chi_im**2) - chi_re, 0)
        ds.col5_abs = (SQRT2 * osc_interp / C_CM_S) * np.sqrt(term) / 1e5

    def _update_dataset_list(self):
        for w in self.dataset_frame.winfo_children(): w.destroy()
        for i, ds in enumerate(self.datasets):
            row = ttk.Frame(self.dataset_frame)
            row.pack(fill=tk.X, pady=2, padx=2)
            ds._vis_var = tk.BooleanVar(value=ds.visible)
            ds._vis_var.trace_add('write', lambda *args, idx=i: self._toggle_vis(idx))
            ttk.Checkbutton(row, variable=ds._vis_var).pack(side=tk.LEFT)
            ds._label_var = tk.StringVar(value=ds.label)
            ds._label_var.trace_add('write', lambda *args, idx=i: self._update_lbl(idx))
            ttk.Entry(row, textvariable=ds._label_var, width=15).pack(side=tk.LEFT, padx=2)
            ttk.Button(row, text="✕", width=3, command=lambda idx=i: self._remove_ds(idx)).pack(side=tk.LEFT, padx=(5,0))
            
    def _toggle_vis(self, i): self.datasets[i].visible = self.datasets[i]._vis_var.get(); self._update_plot()
    def _update_lbl(self, i): self.datasets[i].label = self.datasets[i]._label_var.get(); self._update_plot()
    def _remove_ds(self, i): self.datasets.pop(i); self._update_dataset_list(); self._update_plot()
    
    def _get_chi_data(self, ds):
        if not ds.chi_components: return None, None, None
        diag = [ds.chi_components[c] for c in ["chi_1_1", "chi_2_2", "chi_3_3"] if c in ds.chi_components]
        if diag: return diag[0].energy, sum(c.re_chi for c in diag)/len(diag), sum(c.im_chi for c in diag)/len(diag)
        return None, None, None
        
    def _safe_get_shift(self, var):
        try: return var.get()
        except tk.TclError: return 0.0
        
    def _update_plot(self):
        self.ax.clear()
        colors = plt.cm.tab10(np.linspace(0, 1, max(1, len(self.datasets))))
        has_data = False
        
        shift_ev = self._safe_get_shift(self.global_shift_ev)
        shift_nm = self._safe_get_shift(self.global_shift_nm)
        
        for i, ds in enumerate(self.datasets):
            if not ds.visible: continue
            # Apply global shift dynamically based on mode
            if self.current_x_axis == "eV":
                x = ds.col1_energy + shift_ev if ds.col1_energy is not None else None
            else:
                x = ds.col6_wavelength + shift_nm if ds.col6_wavelength is not None else None
            if x is None: continue
            
            y = None
            if self.active_quantity == "re_chi" and ds.col2_re is not None: y = ds.col2_re * self.y_scale
            elif self.active_quantity == "im_chi" and ds.col3_im is not None: y = ds.col3_im * self.y_scale
            elif self.active_quantity == "oscillator" and ds.col4_osc is not None: y = ds.col4_osc * self.y_scale
            elif self.active_quantity == "absorption" and ds.col5_abs is not None: y = ds.col5_abs * self.y_scale
            
            if y is not None:
                self.ax.plot(x, y, color=colors[i], linestyle='-', linewidth=self.lw_var.get(), label=ds.label or f"D{i+1}")
                has_data = True
                
        if has_data:
            self.ax.set_xlim(self.x_min_var.get(), self.x_max_var.get())
            self.ax.set_ylim(bottom=0)
            xlabel = r'$\hbar\omega$ (eV)' if self.current_x_axis == "eV" else r'Wavelength (nm)'
            self.ax.set_xlabel(xlabel, fontsize=14)
            
            q = self.quantity_var.get()
            if "Re" in q or "Im" in q: ylabel = r'$\chi$ (e²a₀²/eV)'
            elif "Osc" in q: ylabel = "Oscillator Strength"
            else: ylabel = r'Absorption $\alpha$ ($\times 10^5$ cm$^{-1}$)'
            self.ax.set_ylabel(ylabel, fontsize=14)
            self.ax.legend(fontsize=11, loc='best')
        else:
            self.ax.text(0.5, 0.5, 'No data loaded', transform=self.ax.transAxes, ha='center', va='center', fontsize=16)
            self.ax.set_xlabel(r'$\hbar\omega$ (eV)')
            self.ax.set_ylabel("Intensity")
            
        self.fig.tight_layout()
        self.canvas.draw_idle()
        
    def _reset_all(self):
        self.datasets.clear()
        self._update_dataset_list()
        self.x_mode_var.set("Energy (eV)")
        self._on_x_mode_change()
        self.quantity_var.set("Re(χ)")
        self._on_quantity_change()
        self.y_scale_var.set(1.0)
        self.lw_var.set(1.5)
        self.global_shift_ev.set(0.0)
        self.global_shift_nm.set(0.0)
        self._update_plot()
        messagebox.showinfo("Reset", "All settings cleared and datasets removed.")

    def _export_png(self):
        fp = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")], title="Export PNG (27x24 cm)")
        if not fp: return
        fig, ax = plt.subplots(figsize=(27/2.54, 24/2.54))
        fig.set_dpi(300)
        colors = plt.cm.tab10(np.linspace(0, 1, max(1, len(self.datasets))))
        has_data = False
        
        shift_ev = self._safe_get_shift(self.global_shift_ev)
        shift_nm = self._safe_get_shift(self.global_shift_nm)
        
        for i, ds in enumerate(self.datasets):
            if not ds.visible: continue
            if self.current_x_axis == "eV":
                x = ds.col1_energy + shift_ev if ds.col1_energy is not None else None
            else:
                x = ds.col6_wavelength + shift_nm if ds.col6_wavelength is not None else None
            if x is None: continue
                
            y = None
            if self.active_quantity == "re_chi" and ds.col2_re is not None: y = ds.col2_re * self.y_scale
            elif self.active_quantity == "im_chi" and ds.col3_im is not None: y = ds.col3_im * self.y_scale
            elif self.active_quantity == "oscillator" and ds.col4_osc is not None: y = ds.col4_osc * self.y_scale
            elif self.active_quantity == "absorption" and ds.col5_abs is not None: y = ds.col5_abs * self.y_scale
            
            if y is not None:
                ax.plot(x, y, color=colors[i], linestyle='-', linewidth=self.lw_var.get(), label=ds.label or f"D{i+1}")
                has_data = True
        if has_data:
            ax.set_xlim(self.x_min_var.get(), self.x_max_var.get())
            ax.set_ylim(bottom=0)
            ax.set_xlabel(r'$\hbar\omega$ (eV)' if self.current_x_axis == "eV" else r'Wavelength (nm)', fontsize=14)
            q = self.quantity_var.get()
            if "Re" in q or "Im" in q: ylabel = r'$\chi$ (e²a₀²/eV)'
            elif "Osc" in q: ylabel = "Oscillator Strength"
            else: ylabel = r'Absorption $\alpha$ ($\times 10^5$ cm$^{-1}$)'
            ax.set_ylabel(ylabel, fontsize=14)
            ax.legend(fontsize=11, loc='best')
        fig.tight_layout()
        fig.savefig(fp, dpi=300, bbox_inches='tight')
        plt.close(fig)
        messagebox.showinfo("Export", f"Successfully exported:\n{fp}")

def main():
    root = tk.Tk()
    SpectrumPlotterApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()