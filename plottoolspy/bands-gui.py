import tkinter as tk
from tkinter import filedialog, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import re

class BandPlotterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Bands Structure plotter")
        self.root.geometry("1300x850")

        # --- Variables ---
        self.sym_path = tk.StringVar()
        self.data_path = tk.StringVar()
        self.dos_path = tk.StringVar()
        self.fermi_val = tk.DoubleVar(value=0.0)
        self.zoom_step = tk.DoubleVar(value=1.0)
        self.show_lines = tk.BooleanVar(value=True)
        self.show_dos = tk.BooleanVar(value=False)
        self.sym_labels_raw = tk.StringVar(value="G, X, R, Z, G, M, A, Z")
        
        self.sym_coords = []
        self.x_data, self.y_data = None, None
        self.dos_e, self.dos_val = None, None

        # --- Sidebar UI ---
        sidebar = tk.Frame(root, width=350, padx=15, pady=15, bg="#f4f4f4")
        sidebar.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(sidebar, text="FILE INPUTS", font=('Arial', 10, 'bold'), bg="#f4f4f4").pack(anchor='w')
        self.create_file_row(sidebar, "Bands Output ('7b'... .out):", self.sym_path, self.load_sym_file)
        self.create_file_row(sidebar, "Band Data (.gnu):", self.data_path, self.load_data_file)
        self.create_file_row(sidebar, "DOS File (.dos):", self.dos_path, self.load_dos_file)

        # Fermi Monitor
        tk.Label(sidebar, text="FERMI MONITOR (eV)", font=('Arial', 9, 'bold'), bg="#f4f4f4").pack(anchor='w', pady=(15,0))
        tk.Label(sidebar, textvariable=self.fermi_val, font=('Arial', 17, 'bold'), fg="#666666", bg="#f4f4f4").pack(pady=2)

        # Symmetry Labels
        tk.Label(sidebar, text="SYMMETRY LABELS:", font=('Arial', 8, 'bold'), bg="#f4f4f4").pack(anchor='w', pady=(10,0))
        tk.Entry(sidebar, textvariable=self.sym_labels_raw).pack(fill=tk.X, pady=2)

        # View Settings
        tk.Label(sidebar, text="VIEW SETTINGS", font=('Arial', 10, 'bold'), bg="#f4f4f4").pack(anchor='w', pady=(15,0))
        tk.Checkbutton(sidebar, text="Show Symmetry Lines", variable=self.show_lines, bg="#f4f4f4", command=self.update_plot).pack(anchor='w')
        tk.Checkbutton(sidebar, text="Show DOS Panel", variable=self.show_dos, bg="#f4f4f4", command=self.update_plot).pack(anchor='w')
        
        self.create_zoom_ctrl(sidebar, "Y-Zoom", 'y')
        self.create_zoom_ctrl(sidebar, "X-Zoom", 'x')
        
        tk.Label(sidebar, text="Step Size:", bg="#f4f4f4", font=('Arial', 8)).pack(anchor='w')
        tk.Entry(sidebar, textvariable=self.zoom_step, width=10).pack(anchor='w')

        # Control Buttons
        tk.Button(sidebar, text="CLEAR ALL / FRESH START", command=self.clear_all, bg="#95a5a6", fg="white").pack(fill=tk.X, pady=(20,5))
        tk.Button(sidebar, text="RESET VIEW", command=self.reset_view, bg="#e67e22", fg="white").pack(fill=tk.X, pady=5)
        tk.Button(sidebar, text="EXTRACT PNG", command=self.export_png, bg="#3498db", fg="white").pack(fill=tk.X, pady=5)
        tk.Button(sidebar, text="UPDATE PLOT", command=self.update_plot, bg="#2ecc71", fg="white", font=('Arial', 10, 'bold'), height=2).pack(fill=tk.X, pady=10)

        # Footer
        footer = tk.Frame(sidebar, bg="#f4f4f4")
        footer.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
        tk.Label(footer, text="v0.2 khai 2026", font=('Arial', 8, 'bold'), fg="#888888", bg="#f4f4f4").pack()
        tk.Label(footer, text="ai-slop by khai", font=('Arial', 7, 'italic'), fg="#aaaaaa", bg="#f4f4f4").pack()

        # --- Plot Area (27cm x 24cm) ---
        self.fig = plt.figure(figsize=(27/2.54, 24/2.54))
        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)

    # --- UI Helpers ---
    def create_file_row(self, master, label, var, cmd):
        tk.Label(master, text=label, bg="#f4f4f4", font=('Arial', 8)).pack(anchor='w', pady=(5,0))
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

    # --- File Logic ---
    def clear_all(self):
        self.sym_path.set(""); self.data_path.set(""); self.dos_path.set("")
        self.fermi_val.set(0.0); self.sym_coords = []
        self.x_data, self.y_data = None, None
        self.dos_e, self.dos_val = None, None
        self.fig.clear(); self.canvas.draw()

    def load_dos_file(self):
        path = filedialog.askopenfilename()
        if path:
            self.dos_path.set(path)
            try:
                with open(path, 'r') as f:
                    header = f.readline()
                    match = re.search(r"EFermi\s*=\s*([\d\.-]+)", header)
                    if match: self.fermi_val.set(float(match.group(1)))
                data = np.genfromtxt(path, skip_header=1)
                self.dos_e, self.dos_val = data[:, 0], data[:, 1]
                self.update_plot()
            except Exception as e: messagebox.showerror("DOS Error", str(e))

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
            try: data = np.loadtxt(path, encoding='utf-16')
            except: data = np.loadtxt(path)
            self.x_data, self.y_data = data[:, 0], data[:, 1]
            self.update_plot()

    def extract_coords(self, file_path):
        pattern = re.compile(r"x coordinate\s+([-+]?\d*\.\d+|\d+)")
        coords = []
        for enc in ['utf-16', 'utf-16-le', 'utf-8']:
            try:
                with open(file_path, 'r', encoding=enc) as f:
                    for line in f:
                        match = pattern.search(line)
                        if match: coords.append(float(match.group(1)))
                if coords: return coords
            except: continue
        return []

    # --- Plotting Logic ---
    def update_plot(self):
        if self.x_data is None: return
        self.fig.clear()
        
        # Grid setup for Dual Plot
        if self.show_dos.get() and self.dos_e is not None:
            gs = self.fig.add_gridspec(1, 2, width_ratios=[4, 1.2], wspace=0.08)
            ax1 = self.fig.add_subplot(gs[0])
            ax2 = self.fig.add_subplot(gs[1], sharey=ax1)
        else:
            ax1 = self.fig.add_subplot(111)
            ax2 = None

        ef = self.fermi_val.get()
        y_shifted = self.y_data - ef

        # Vertical Lines
        if self.show_lines.get():
            for coord in self.sym_coords:
                ax1.axvline(coord, color='red', linestyle='-', linewidth=0.8, alpha=0.4)
        
        ax1.axhline(0, color='blue', linestyle='--', linewidth=1.2)

        # Plot Bands
        breaks = np.where(np.diff(self.x_data) < -0.01)[0] + 1
        x_bands = np.split(self.x_data, breaks)
        y_bands = np.split(y_shifted, breaks)
        for bx, by in zip(x_bands, y_bands):
            ax1.plot(bx, by, color='black', linewidth=1.1)

        # Axis Formatting
        ax1.set_ylabel('Energy (eV - Ef)', fontsize=12)
        if self.sym_coords:
            ax1.set_xticks(self.sym_coords)
            raw_labels = self.sym_labels_raw.get().split(',')
            clean_labels = [label.strip().replace('G', r'$\Gamma$') for label in raw_labels]
            if len(clean_labels) == len(self.sym_coords):
                ax1.set_xticklabels(clean_labels)
            ax1.set_xlim(min(self.sym_coords), max(self.sym_coords))
        
        ax1.set_ylim(-8, 8)

        # DOS Panel
        if ax2 is not None:
            ax2.plot(self.dos_val, self.dos_e - ef, color='black', linewidth=1.0)
            ax2.fill_betweenx(self.dos_e - ef, self.dos_val, alpha=0.2, color='gray')
            ax2.axhline(0, color='blue', linestyle='--', alpha=0.7)
            ax2.set_xlabel('DOS', fontsize=10)
            ax2.tick_params(labelleft=False)

        self.fig.tight_layout()
        self.canvas.draw()

    def adjust_zoom(self, axis, direction):
        step = self.zoom_step.get()
        # Find the primary axis (ax1)
        ax = self.fig.axes[0]
        if axis == 'y':
            ymin, ymax = ax.get_ylim()
            ax.set_ylim(ymin - (step * direction), ymax + (step * direction))
        else:
            xmin, xmax = ax.get_xlim()
            ax.set_xlim(xmin - (step * direction), xmax + (step * direction))
        self.canvas.draw()

    def reset_view(self):
        ax = self.fig.axes[0]
        if self.sym_coords: ax.set_xlim(min(self.sym_coords), max(self.sym_coords))
        ax.set_ylim(-8, 8)
        self.canvas.draw()

    def export_png(self):
        path = filedialog.asksaveasfilename(defaultextension=".png")
        if path: self.fig.savefig(path, dpi=300)

if __name__ == "__main__":
    root = tk.Tk()
    app = BandPlotterGUI(root)
    root.mainloop()
