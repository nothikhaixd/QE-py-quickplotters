import tkinter as tk
from tkinter import filedialog, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import re

class BandPlotterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("QE Bands compare - v0.5")
        self.root.geometry("1400x900")

        # --- Variables ---
        self.sym_path = tk.StringVar()
        self.data_path, self.comp_path = tk.StringVar(), tk.StringVar()
        self.dos_path, self.dos_comp_path = tk.StringVar(), tk.StringVar()
        self.fermi1, self.fermi2 = tk.DoubleVar(value=0.0), tk.DoubleVar(value=0.0)
        self.zoom_step = tk.DoubleVar(value=1.0)
        self.show_lines, self.show_dos, self.show_comp = tk.BooleanVar(value=True), tk.BooleanVar(value=False), tk.BooleanVar(value=False)
        self.sym_labels_raw = tk.StringVar(value="G, X, R, Z, G, M, A, Z")
        
        self.sym_coords = []
        self.x1, self.y1, self.x2, self.y2 = None, None, None, None
        self.d1_e, self.d1_v, self.d2_e, self.d2_v = None, None, None, None

        # --- Sidebar ---
        sidebar = tk.Frame(root, width=380, padx=15, pady=15, bg="#f4f4f4")
        sidebar.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(sidebar, text="FILE INPUTS", font=('Arial', 10, 'bold'), bg="#f4f4f4").pack(anchor='w')
        self.create_file_row(sidebar, "Bands Symmetry (.out):", self.sym_path, self.load_sym_file)
        self.create_file_row(sidebar, "Main Bands (.gnu):", self.data_path, self.load_data_file)
        self.create_file_row(sidebar, "Compare Bands (.gnu):", self.comp_path, self.load_comp_file)
        self.create_file_row(sidebar, "Main DOS (.dos):", self.dos_path, self.load_dos_file)
        self.create_file_row(sidebar, "Compare DOS (.dos):", self.dos_comp_path, self.load_dos_comp_file)

        # Fermi Monitors
        mon_frame = tk.Frame(sidebar, bg="#f4f4f4")
        mon_frame.pack(fill=tk.X, pady=10)
        tk.Label(mon_frame, text="FERMI 1 (eV)", font=('Arial', 8, 'bold'), fg="#666666", bg="#f4f4f4").grid(row=0, column=0)
        tk.Label(mon_frame, textvariable=self.fermi1, font=('Arial', 14, 'bold'), fg="#666666", bg="#f4f4f4").grid(row=1, column=0, padx=10)
        tk.Label(mon_frame, text="FERMI 2 (eV)", font=('Arial', 8, 'bold'), fg="#2ecc71", bg="#f4f4f4").grid(row=0, column=1)
        tk.Label(mon_frame, textvariable=self.fermi2, font=('Arial', 14, 'bold'), fg="#2ecc71", bg="#f4f4f4").grid(row=1, column=1, padx=10)

        # Symmetry Labels
        tk.Label(sidebar, text="SYMMETRY LABELS:", font=('Arial', 8, 'bold'), bg="#f4f4f4").pack(anchor='w', pady=(10,0))
        tk.Entry(sidebar, textvariable=self.sym_labels_raw).pack(fill=tk.X, pady=2)

        # View Settings
        tk.Label(sidebar, text="VIEW SETTINGS", font=('Arial', 10, 'bold'), bg="#f4f4f4").pack(anchor='w', pady=(15,0))
        tk.Checkbutton(sidebar, text="Show Symmetry Lines", variable=self.show_lines, bg="#f4f4f4").pack(anchor='w')
        tk.Checkbutton(sidebar, text="Show DOS Panel", variable=self.show_dos, bg="#f4f4f4").pack(anchor='w')
        tk.Checkbutton(sidebar, text="ENABLE COMPARISON LAYER", variable=self.show_comp, bg="#f4f4f4", font=('Arial', 8, 'bold')).pack(anchor='w')
        
        self.create_zoom_ctrl(sidebar, "Y-Zoom", 'y')
        self.create_zoom_ctrl(sidebar, "X-Zoom", 'x')
        tk.Label(sidebar, text="Step Size:", bg="#f4f4f4").pack(anchor='w')
        tk.Entry(sidebar, textvariable=self.zoom_step, width=10).pack(anchor='w')

        tk.Button(sidebar, text="RESET PLOT VIEW", command=self.reset_view, bg="#e67e22", fg="white").pack(fill=tk.X, pady=(15,5))
        tk.Button(sidebar, text="CLEAR ALL", command=self.clear_all, bg="#95a5a6", fg="white").pack(fill=tk.X, pady=5)
        tk.Button(sidebar, text="EXTRACT PNG", command=self.export_png, bg="#3498db", fg="white").pack(fill=tk.X, pady=5)
        tk.Button(sidebar, text="UPDATE PLOT", command=self.update_plot, bg="#2ecc71", fg="white", font=('Arial', 10, 'bold'), height=2).pack(fill=tk.X, pady=10)
        
        # Footer
        footer = tk.Frame(sidebar, bg="#f4f4f4")
        footer.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
        tk.Label(footer, text="v0.5 khai 2026", font=('Arial', 8, 'bold'), fg="#888888", bg="#f4f4f4").pack()
        tk.Label(footer, text="ai-slop by khai", font=('Arial', 7, 'italic'), fg="#aaaaaa", bg="#f4f4f4").pack()

        self.fig = plt.figure(figsize=(27/2.54, 24/2.54))
        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)

    # --- UI Helpers ---
    def create_file_row(self, master, label, var, cmd):
        tk.Label(master, text=label, bg="#f4f4f4", font=('Arial', 8)).pack(anchor='w', pady=(2,0))
        row = tk.Frame(master, bg="#f4f4f4")
        row.pack(fill=tk.X)
        tk.Entry(row, textvariable=var, font=('Arial', 8)).pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(row, text="...", command=cmd).pack(side=tk.RIGHT, padx=2)

    def create_zoom_ctrl(self, master, label, axis):
        frame = tk.Frame(master, bg="#f4f4f4")
        frame.pack(fill=tk.X, pady=2)
        tk.Label(frame, text=label, bg="#f4f4f4", font=('Arial', 8)).pack(side=tk.LEFT)
        tk.Button(frame, text="-", width=4, command=lambda: self.adjust_zoom(axis, 1)).pack(side=tk.RIGHT)
        tk.Button(frame, text="+", width=4, command=lambda: self.adjust_zoom(axis, -1)).pack(side=tk.RIGHT)

    # --- Data Loaders ---
    def load_dos_file(self):
        path = filedialog.askopenfilename()
        if path:
            self.dos_path.set(path)
            try:
                with open(path, 'r') as f:
                    header = f.readline()
                    m = re.search(r"EFermi\s*=\s*([\d\.-]+)", header)
                    if m: self.fermi1.set(float(m.group(1)))
                d = np.genfromtxt(path, skip_header=1)
                self.d1_e, self.d1_v = d[:, 0], d[:, 1]
                self.update_plot()
            except: pass

    def load_dos_comp_file(self):
        path = filedialog.askopenfilename()
        if path:
            self.dos_comp_path.set(path)
            try:
                with open(path, 'r') as f:
                    header = f.readline()
                    m = re.search(r"EFermi\s*=\s*([\d\.-]+)", header)
                    if m: self.fermi2.set(float(m.group(1)))
                d = np.genfromtxt(path, skip_header=1)
                self.d2_e, self.d2_v = d[:, 0], d[:, 1]
                self.update_plot()
            except: pass

    def load_sym_file(self):
        path = filedialog.askopenfilename()
        if path:
            self.sym_path.set(path)
            self.sym_coords = self.extract_coords(path)
            self.update_plot()

    def load_data_file(self):
        path = filedialog.askopenfilename()
        if path:
            self.data_path.set(path)
            d = np.loadtxt(path)
            self.x1, self.y1 = d[:, 0], d[:, 1]
            self.update_plot()

    def load_comp_file(self):
        path = filedialog.askopenfilename()
        if path:
            self.comp_path.set(path)
            d = np.loadtxt(path)
            self.x2, self.y2 = d[:, 0], d[:, 1]
            self.update_plot()

    def extract_coords(self, path):
        pat = re.compile(r"x coordinate\s+([-+]?\d*\.\d+|\d+)")
        coords = []
        for e in ['utf-16', 'utf-16-le', 'utf-8']:
            try:
                with open(path, 'r', encoding=e) as f:
                    for line in f:
                        m = pat.search(line)
                        if m: coords.append(float(m.group(1)))
                if coords: return coords
            except: continue
        return []

    # --- Plotting ---
    def update_plot(self):
        if self.x1 is None: return
        self.fig.clear()
        
        if self.show_dos.get() and self.d1_e is not None:
            gs = self.fig.add_gridspec(1, 2, width_ratios=[4, 1.2], wspace=0.05)
            ax1 = self.fig.add_subplot(gs[0])
            ax2 = self.fig.add_subplot(gs[1], sharey=ax1)
        else:
            ax1 = self.fig.add_subplot(111)
            ax2 = None

        ef1 = self.fermi1.get()
        
        b1 = np.where(np.diff(self.x1) < -0.01)[0] + 1
        x1_split = np.split(self.x1, b1)
        y1_split = np.split(self.y1 - ef1, b1)
        for i, (bx, by) in enumerate(zip(x1_split, y1_split)):
            label = "Main System" if i == 0 else ""
            ax1.plot(bx, by, color='black', linewidth=1.2, label=label)
        
        ax1.axhline(0, color='blue', linestyle='--', linewidth=1.2, alpha=0.8)
        ax1.text(0.01, 0.1, "Fermi 1", color='blue', transform=ax1.get_yaxis_transform(), fontsize=9)

        if self.show_comp.get() and self.x2 is not None:
            ef2 = self.fermi2.get()
            b2 = np.where(np.diff(self.x2) < -0.01)[0] + 1
            x2_split = np.split(self.x2, b2)
            y2_split = np.split(self.y2 - ef1, b2) 
            for i, (bx, by) in enumerate(zip(x2_split, y2_split)):
                label = "Compare System" if i == 0 else ""
                ax1.plot(bx, by, color='#2ecc71', linewidth=1.2, label=label)
            
            shift = ef2 - ef1
            ax1.axhline(shift, color='#3498db', linestyle='--', linewidth=1.2, alpha=0.6)
            ax1.text(0.01, shift + 0.1, "Fermi 2", color='#3498db', transform=ax1.get_yaxis_transform(), fontsize=9)

        if self.show_lines.get():
            for c in self.sym_coords: ax1.axvline(c, color='red', linestyle='-', linewidth=0.8, alpha=0.2)

        ax1.set_ylabel('Energy (eV - Ef1)', fontsize=12, fontweight='bold')
        if self.sym_coords:
            ax1.set_xticks(self.sym_coords)
            lbls = [l.strip().replace('G', r'$\Gamma$') for l in self.sym_labels_raw.get().split(',')]
            if len(lbls) == len(self.sym_coords): ax1.set_xticklabels(lbls)
            ax1.set_xlim(min(self.sym_coords), max(self.sym_coords))
        
        ax1.set_ylim(-8, 8)
        
        # Legend
        if self.show_comp.get():
            ax1.legend(loc='upper right', fontsize=9, frameon=True)

        if ax2:
            ax2.plot(self.d1_v, self.d1_e - ef1, color='black', linewidth=1.0)
            ax2.fill_betweenx(self.d1_e - ef1, self.d1_v, color='gray', alpha=0.2)
            if self.show_comp.get() and self.d2_e is not None:
                ax2.plot(self.d2_v, self.d2_e - ef1, color='#2ecc71', linewidth=1.0)
                ax2.fill_betweenx(self.d2_e - ef1, self.d2_v, color='#2ecc71', alpha=0.1)
            ax2.tick_params(labelleft=False)
            ax2.set_xlabel('DOS')

        self.canvas.draw()

    def adjust_zoom(self, axis, direction):
        if not self.fig.axes: return
        ax = self.fig.axes[0]
        step = self.zoom_step.get()
        if axis == 'y':
            y1, y2 = ax.get_ylim()
            ax.set_ylim(y1 - (step * direction), y2 + (step * direction))
        else:
            x1, x2 = ax.get_xlim()
            ax.set_xlim(x1 - (step * direction), x2 + (step * direction))
        self.canvas.draw()

    def reset_view(self):
        if not self.fig.axes: return
        ax = self.fig.axes[0]
        if self.sym_coords: ax.set_xlim(min(self.sym_coords), max(self.sym_coords))
        ax.set_ylim(-8, 8)
        self.canvas.draw()

    def clear_all(self):
        for v in [self.sym_path, self.data_path, self.comp_path, self.dos_path, self.dos_comp_path]: v.set("")
        self.fermi1.set(0.0); self.fermi2.set(0.0)
        self.x1 = None; self.x2 = None; self.fig.clear(); self.canvas.draw()

    def export_png(self):
        path = filedialog.asksaveasfilename(defaultextension=".png", 
                                            filetypes=[("PNG Files", "*.png"), ("All Files", "*.*")])
        if path:
            self.fig.savefig(path, dpi=300, bbox_inches='tight')
            messagebox.showinfo("Export Success", f"Plot saved to:\n{path}")

if __name__ == "__main__":
    root = tk.Tk()
    app = BandPlotterGUI(root)
    root.mainloop()
