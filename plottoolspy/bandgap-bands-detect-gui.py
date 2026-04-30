import tkinter as tk
from tkinter import filedialog, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # type: ignore[import]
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

        # --- [NEW] Gap & Chemistry State ---
        self.manual_gap_var = tk.BooleanVar(value=False)
        self.gap_vbm = None
        self.gap_cbm = None
        self._drag_active = False
        self._drag_y0 = None
        self._temp_span = None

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

        # --- [NEW] Band Gap & Chemistry UI ---
        gap_frame = tk.Frame(sidebar, bg="#f4f4f4")
        gap_frame.pack(fill=tk.X, pady=(15, 5))
        
        tk.Label(gap_frame, text="BAND GAP & CHEMISTRY", font=('Arial', 9, 'bold'), bg="#f4f4f4").pack(anchor='w')
        self.chk_manual = tk.Checkbutton(gap_frame, text="Manual Energy Selection", variable=self.manual_gap_var, command=self._toggle_gap_mode, bg="#f4f4f4")
        self.chk_manual.pack(anchor='w')
        self.btn_detect_gap = tk.Button(gap_frame, text="🔍 Auto Detect Gap", command=self.detect_gap, bg="#8e44ad", fg="white")
        self.btn_detect_gap.pack(fill=tk.X, pady=3)
        
        info_grid = tk.Frame(gap_frame, bg="#f4f4f4")
        info_grid.pack(fill=tk.X, pady=2)
        
        self.lbl_gap = tk.Label(info_grid, text="Gap: -- eV", font=('Arial', 8, 'bold'), fg="#e74c3c", bg="#f4f4f4", anchor='w')
        self.lbl_gap.grid(row=0, column=0, sticky='w')
        self.lbl_homo = tk.Label(info_grid, text="HOMO(VBM): --", font=('Arial', 8), fg="#2980b9", bg="#f4f4f4", anchor='w')
        self.lbl_homo.grid(row=1, column=0, sticky='w')
        self.lbl_lumo = tk.Label(info_grid, text="LUMO(CBM): --", font=('Arial', 8), fg="#27ae60", bg="#f4f4f4", anchor='w')
        self.lbl_lumo.grid(row=2, column=0, sticky='w')
        
        self.lbl_hardness = tk.Label(info_grid, text="η: -- eV", font=('Arial', 8), fg="#8e44ad", bg="#f4f4f4", anchor='w')
        self.lbl_hardness.grid(row=0, column=1, sticky='w')
        self.lbl_potential = tk.Label(info_grid, text="μ: -- eV", font=('Arial', 8), fg="#8e44ad", bg="#f4f4f4", anchor='w')
        self.lbl_potential.grid(row=1, column=1, sticky='w')
        self.lbl_electro = tk.Label(info_grid, text="ω: -- eV", font=('Arial', 8), fg="#8e44ad", bg="#f4f4f4", anchor='w')
        self.lbl_electro.grid(row=2, column=1, sticky='w')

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
        
        # [NEW] Canvas mouse bindings for manual gap selection
        self.canvas.mpl_connect('button_press_event', self._on_gap_press)
        self.canvas.mpl_connect('motion_notify_event', self._on_gap_move)
        self.canvas.mpl_connect('button_release_event', self._on_gap_release)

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

    # --- [NEW] Gap & Chemistry Logic ---
    def _toggle_gap_mode(self):
        is_manual = self.manual_gap_var.get()
        self.btn_detect_gap.config(state=tk.DISABLED if is_manual else tk.NORMAL)
        if is_manual:
            self.lbl_gap.config(text="Drag vertically on plot", fg="#8e44ad")
        else:
            self.lbl_gap.config(text="Gap: -- eV", fg="#e74c3c")
        self.gap_vbm = self.gap_cbm = None
        self.update_plot()

    def _clear_descriptors(self):
        self.lbl_gap.config(text="Gap: -- eV", fg="#e74c3c")
        self.lbl_homo.config(text="HOMO(VBM): --")
        self.lbl_lumo.config(text="LUMO(CBM): --")
        self.lbl_hardness.config(text="η: -- eV")
        self.lbl_potential.config(text="μ: -- eV")
        self.lbl_electro.config(text="ω: -- eV")

    def _update_descriptors(self, vbm, cbm):
        self.lbl_homo.config(text=f"HOMO(VBM): {vbm:.3f}")
        self.lbl_lumo.config(text=f"LUMO(CBM): {cbm:.3f}")
        self.gap_vbm, self.gap_cbm = vbm, cbm
        
        gap = cbm - vbm
        self.lbl_gap.config(text=f"Gap: {gap:.3f} eV", fg="#2980b9")
        
        if gap > 1e-4:
            hardness = gap / 2.0
            potential = -(cbm + vbm) / 2.0
            electrophilicity = (potential ** 2) / (2 * hardness)
            self.lbl_hardness.config(text=f"η: {hardness:.3f} eV")
            self.lbl_potential.config(text=f"μ: {potential:.3f} eV")
            self.lbl_electro.config(text=f"ω: {electrophilicity:.3f} eV")
        else:
            self.lbl_hardness.config(text="η: -- eV")
            self.lbl_potential.config(text="μ: -- eV")
            self.lbl_electro.config(text="ω: -- eV")
        
        self.update_plot()

    def _on_gap_press(self, event):
        if not self.manual_gap_var.get() or self.x_data is None or event.button != 1: return
        ax = self.fig.axes[0] if self.fig.axes else None
        if ax is None or event.inaxes != ax or event.ydata is None: return
        self._drag_active = True
        self._drag_y0 = event.ydata

    def _on_gap_move(self, event):
        if not self._drag_active or event.inaxes is None or event.ydata is None: return
        ax = event.inaxes
        y0, y1 = self._drag_y0, event.ydata
        if self._temp_span: self._temp_span.remove()
        self._temp_span = ax.axhspan(min(y0, y1), max(y0, y1), color='cyan', alpha=0.2, zorder=0)
        self.canvas.draw_idle()

    def _on_gap_release(self, event):
        if not self._drag_active: return
        self._drag_active = False
        if self._temp_span:
            self._temp_span.remove()
            self._temp_span = None
            
        if event.inaxes is None or event.ydata is None or self.x_data is None:
            self.canvas.draw_idle()
            return
            
        vbm, cbm = sorted([self._drag_y0, event.ydata])
        self._update_descriptors(vbm, cbm)

    def detect_gap(self, popup=True):
        if self.y_data is None:
            if popup: messagebox.showwarning("Warning", "Load band data first!")
            return
            
        ef = self.fermi_val.get()
        y_shifted = self.y_data - ef
        
        occ = y_shifted[y_shifted <= 0.0]
        unocc = y_shifted[y_shifted >= 0.0]
        
        if len(occ) == 0 or len(unocc) == 0:
            if popup: messagebox.showinfo("Metallic/Invalid", "No clear gap detected (Metallic or incomplete bands).")
            self._clear_descriptors()
            return
            
        vbm = np.max(occ)
        cbm = np.min(unocc)
        self._update_descriptors(vbm, cbm)
        
        if popup:
            gap = cbm - vbm
            messagebox.showinfo("Band Gap Detected", 
                                f"Gap: {gap:.3f} eV\n"
                                f"HOMO(VBM): {vbm:.3f} eV\n"
                                f"LUMO(CBM): {cbm:.3f} eV")

    def _draw_gap_visuals(self, ax):
        if self.gap_vbm is None or self.gap_cbm is None: return
        ax.axhspan(self.gap_vbm, self.gap_cbm, color='yellow', alpha=0.15, zorder=1)
        ax.axhline(self.gap_vbm, color='green', linestyle=':', linewidth=2, zorder=2)
        ax.axhline(self.gap_cbm, color='orange', linestyle=':', linewidth=2, zorder=2)

    # --- File Logic ---
    def clear_all(self):
        self.sym_path.set(""); self.data_path.set(""); self.dos_path.set("")
        self.fermi_val.set(0.0); self.sym_coords = []
        self.x_data, self.y_data = None, None
        self.dos_e, self.dos_val = None, None
        # [NEW] Reset gap state
        self.gap_vbm = self.gap_cbm = None
        self._clear_descriptors()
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
            # Auto-detect on load if in auto mode
            if not self.manual_gap_var.get():
                self.detect_gap(popup=False)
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

        # [NEW] Draw gap visuals if active
        self._draw_gap_visuals(ax1)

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