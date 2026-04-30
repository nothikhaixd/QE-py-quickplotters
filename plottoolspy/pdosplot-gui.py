import tkinter as tk
from tkinter import filedialog, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import re
import os

class PDOSPlotterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("PDOS Plotter")
        self.root.geometry("1200x850")

        # Data State
        self.fermi_energy = 0.0
        self.dos_layers = [] 
        self.last_dir = os.path.expanduser("~")
        
        self.setup_ui()

    def setup_ui(self):
        sidebar = tk.Frame(self.root, width=250, bg="#f8f9fa", padx=10, pady=10)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(sidebar, text="FERMI ENERGY", font=("Arial", 10, "bold"), bg="#f8f9fa").pack(pady=(5,0))
        self.fermi_label = tk.Label(sidebar, text="Current: 0.000 eV", font=("Consolas", 11), fg="#1565c0", bg="#f8f9fa")
        self.fermi_label.pack(pady=5)
        
        tk.Button(sidebar, text="Load DOS (Auto-Detect)", command=self.load_dos, width=22, bg="#e3f2fd").pack(pady=2)
        tk.Button(sidebar, text="Reset Fermi to 0.0", command=self.reset_fermi, width=22).pack(pady=2)

        tk.Label(sidebar, text="PDOS LAYERS", font=("Arial", 10, "bold"), bg="#f8f9fa").pack(pady=(20, 5))
        tk.Button(sidebar, text="Add PDOS Files (+)", command=self.add_pdos, width=22).pack(pady=2)
        tk.Button(sidebar, text="Remove Selected (-)", command=self.remove_pdos, width=22).pack(pady=2)

        self.listbox = tk.Listbox(sidebar, height=10, selectmode=tk.SINGLE)
        self.listbox.pack(fill=tk.X, pady=5)
        self.listbox.bind('<<ListboxSelect>>', self.toggle_visibility)

        tk.Label(sidebar, text="ZOOM (SYMMETRIC)", font=("Arial", 10, "bold"), bg="#f8f9fa").pack(pady=(20, 5))
        
        x_frame = tk.Frame(sidebar, bg="#f8f9fa")
        x_frame.pack(fill=tk.X)
        tk.Label(x_frame, text="X Step:", bg="#f8f9fa", font=("Arial", 8)).pack(side=tk.LEFT)
        self.x_zoom_val = tk.Entry(x_frame, width=5)
        self.x_zoom_val.insert(0, "1.0")
        self.x_zoom_val.pack(side=tk.LEFT, padx=2)
        tk.Button(x_frame, text="In", command=lambda: self.apply_zoom('x', -1), width=5).pack(side=tk.LEFT)
        tk.Button(x_frame, text="Out", command=lambda: self.apply_zoom('x', 1), width=5).pack(side=tk.LEFT)

        y_frame = tk.Frame(sidebar, bg="#f8f9fa")
        y_frame.pack(fill=tk.X, pady=5)
        tk.Label(y_frame, text="Y Step:", bg="#f8f9fa", font=("Arial", 8)).pack(side=tk.LEFT)
        self.y_zoom_val = tk.Entry(y_frame, width=5)
        self.y_zoom_val.insert(0, "5.0")
        self.y_zoom_val.pack(side=tk.LEFT, padx=2)
        tk.Button(y_frame, text="In", command=lambda: self.apply_zoom('y', -1), width=5).pack(side=tk.LEFT)
        tk.Button(y_frame, text="Out", command=lambda: self.apply_zoom('y', 1), width=5).pack(side=tk.LEFT)

        tk.Button(sidebar, text="Reset Plot View", command=self.reset_plot_view, width=22).pack(pady=10)
        tk.Button(sidebar, text="Export PNG", command=self.export_png, width=22, bg="#d4edda").pack(pady=5)

        info_frame = tk.Frame(sidebar, bg="#f8f9fa")
        info_frame.pack(side=tk.BOTTOM, fill=tk.X)
        tk.Label(info_frame, text="v0.1 | khai 2026", font=("Arial", 8), fg="#9e9e9e", bg="#f8f9fa").pack()
        tk.Label(info_frame, text="ai-slop by khai", font=("Courier", 8, "italic"), fg="#9e9e9e", bg="#f8f9fa").pack()

        cm_to_inch = 1/2.54
        self.fig, self.ax = plt.subplots(figsize=(27 * cm_to_inch, 24 * cm_to_inch))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root)
        self.canvas.get_tk_widget().pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.reset_plot_view()

    def format_label(self, path):
        # includes like almost ALL the periodic table elements. this is the auto label part.
        periods = {
            'H': 1, 'He': 1,
            'Li': 2, 'Be': 2, 'B': 2, 'C': 2, 'N': 2, 'O': 2, 'F': 2, 'Ne': 2,
            'Na': 3, 'Mg': 3, 'Al': 3, 'Si': 3, 'P': 3, 'S': 3, 'Cl': 3, 'Ar': 3,
            'K': 4, 'Ca': 4, 'Sc': 4, 'Ti': 4, 'V': 4, 'Cr': 4, 'Mn': 4, 'Fe': 4, 'Co': 4, 'Ni': 4, 'Cu': 4, 'Zn': 4, 'Ga': 4, 'Ge': 4, 'As': 4, 'Se': 4, 'Br': 4, 'Kr': 4,
            'Rb': 5, 'Sr': 5, 'Y': 5, 'Zr': 5, 'Nb': 5, 'Mo': 5, 'Tc': 5, 'Ru': 5, 'Rh': 5, 'Pd': 5, 'Ag': 5, 'Cd': 5, 'In': 5, 'Sn': 5, 'Sb': 5, 'Te': 5, 'I': 5, 'Xe': 5,
            'Cs': 6, 'Ba': 6, 'La': 6, 'Ce': 6, 'Pr': 6, 'Nd': 6, 'Pm': 6, 'Sm': 6, 'Eu': 6, 'Gd': 6, 'Tb': 6, 'Dy': 6, 'Ho': 6, 'Er': 6, 'Tm': 6, 'Yb': 6, 'Lu': 6, 'Hf': 6, 'Ta': 6, 'W': 6, 'Re': 6, 'Os': 6, 'Ir': 6, 'Pt': 6, 'Au': 6, 'Hg': 6, 'Tl': 6, 'Pb': 6, 'Bi': 6, 'Po': 6, 'At': 6, 'Rn': 6,
            'Fr': 7, 'Ra': 7, 'Ac': 7, 'Th': 7, 'Pa': 7, 'U': 7, 'Np': 7, 'Pu': 7, 'Am': 7, 'Cm': 7, 'Bk': 7, 'Cf': 7, 'Es': 7, 'Fm': 7, 'Md': 7, 'No': 7, 'Lr': 7, 'Rf': 7, 'Db': 7, 'Sg': 7, 'Bh': 7, 'Hs': 7, 'Mt': 7, 'Ds': 7, 'Rg': 7, 'Cn': 7, 'Nh': 7, 'Fl': 7, 'Mc': 7, 'Lv': 7, 'Ts': 7, 'Og': 7
        }
        name = os.path.basename(path).replace('.dat', '')
        match = re.search(r'([A-Z][a-z]?)_([spdf])', name)
        if match:
            el, orb = match.group(1), match.group(2)
            row = periods.get(el, 4)
            if orb in ['s', 'p']: n = row
            elif orb == 'd': n = row - 1
            elif orb == 'f': n = row - 2
            return f"{el} {max(1, n)}{orb}"
        return name

    def load_dos(self):
        path = filedialog.askopenfilename(initialdir=self.last_dir, title="Select DOS file")
        if not path: return
        self.last_dir = os.path.dirname(path)
        content = ""
        for enc in ['utf-8', 'utf-16', 'latin-1']:
            try:
                with open(path, 'r', encoding=enc) as f:
                    content = f.read().replace('\x00', '')
                    break
            except: continue
        match = re.search(r'(?:EFermi|Fermi\s*Energy|Ef)\s*[:=]\s*([-+]?\d*\.\d+|\d+)', content, re.I)
        if match:
            self.fermi_energy = float(match.group(1))
            self.update_fermi_display()
            self.refresh_plot()

    def add_pdos(self):
        files = filedialog.askopenfilenames(initialdir=self.last_dir, filetypes=[("Data files", "*.dat")])
        if not files: return
        self.last_dir = os.path.dirname(files[0])
        for f_path in files:
            try:
                e, up, down = [], [], []
                lines = []
                for enc in ['utf-8', 'utf-16', 'latin-1']:
                    try:
                        with open(f_path, 'r', encoding=enc) as f:
                            lines = f.readlines()
                            break
                    except: continue
                for line in lines:
                    line = line.replace('\x00', '').strip()
                    if not line or line.startswith('#'): continue
                    p = line.split()
                    if len(p) >= 3:
                        e.append(float(p[0]))
                        up.append(float(p[1]))
                        down.append(float(p[2]) * -1)
                layer = {'path': f_path, 'label': self.format_label(f_path), 
                         'e': e, 'up': up, 'down': down, 'visible': True}
                self.dos_layers.append(layer)
                self.listbox.insert(tk.END, f"[✔] {layer['label']}")
            except Exception as e: print(f"Error: {e}")
        self.refresh_plot()

    def remove_pdos(self):
        selection = self.listbox.curselection()
        if selection:
            idx = int(selection[0])
            self.dos_layers.pop(idx)
            self.listbox.delete(idx)
            self.refresh_plot()

    def toggle_visibility(self, event):
        selection = self.listbox.curselection()
        if selection:
            idx = int(selection[0])
            self.dos_layers[idx]['visible'] = not self.dos_layers[idx]['visible']
            status = "[✔]" if self.dos_layers[idx]['visible'] else "[ ]"
            new_text = f"{status} {self.dos_layers[idx]['label']}"
            self.listbox.delete(idx)
            self.listbox.insert(idx, new_text)
            self.listbox.selection_set(idx)
            self.refresh_plot()

    def apply_zoom(self, axis, direction):
        try:
            if axis == 'x':
                step = float(self.x_zoom_val.get())
                _, h = self.ax.get_xlim()
                new_limit = max(0.1, h + (step * direction))
                self.ax.set_xlim(-new_limit, new_limit) 
            else:
                step = float(self.y_zoom_val.get())
                _, h = self.ax.get_ylim()
                new_limit = max(0.1, h + (step * direction))
                self.ax.set_ylim(-new_limit, new_limit)
            self.canvas.draw()
        except: pass

    def reset_plot_view(self):
        self.ax.set_xlim(-8, 8)
        self.ax.set_ylim(-15, 15)
        self.refresh_plot()

    def refresh_plot(self):
        xlim, ylim = self.ax.get_xlim(), self.ax.get_ylim()
        self.ax.clear()
        self.ax.axvline(0, color='blue', lw=1.5, ls='--', alpha=0.8)
        self.ax.axhline(0, color='black', lw=1, alpha=0.5)

        for layer in self.dos_layers:
            if layer['visible']:
                shifted_e = [x - self.fermi_energy for x in layer['e']]
                p = self.ax.plot(shifted_e, layer['up'], label=f"{layer['label']}") #original => label=f"{layer['label']} ↑"
                color = p[0].get_color()
                self.ax.plot(shifted_e, layer['down'], color=color, ls='solid',) #label=f"{layer['label']} ↓")

        self.ax.set_xlabel("Energy (eV - Ef)")
        self.ax.set_ylabel("DOS (States/eV)")
        self.ax.set_xlim(xlim)
        self.ax.set_ylim(ylim)
        self.ax.legend(loc='upper right', fontsize='small', ncol=2)
        self.canvas.draw()

    def update_fermi_display(self):
        self.fermi_label.config(text=f"Current: {self.fermi_energy:.4f} eV")

    def reset_fermi(self):
        self.fermi_energy = 0.0
        self.update_fermi_display()
        self.refresh_plot()

    def export_png(self):
        path = filedialog.asksaveasfilename(defaultextension=".png")
        if path: self.fig.savefig(path, dpi=300)

if __name__ == "__main__":
    root = tk.Tk()
    app = PDOSPlotterGUI(root)
    root.mainloop()
