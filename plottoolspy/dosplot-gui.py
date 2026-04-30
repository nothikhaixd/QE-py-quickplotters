import tkinter as tk
from tkinter import filedialog, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import re
import os

class DOSPlotterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DOS Plotter")
        self.root.geometry("1150x950")

        # --- Settings & State ---
        self.DEF_X = 8.0
        self.DEF_Y = 15.0
        self.x_limit = self.DEF_X
        self.y_limit = self.DEF_Y
        self.data_cache = None
        self.last_dir = os.path.expanduser("~") # Safer default start

        # --- UI Layout ---
        self.frame_controls = tk.Frame(root, pady=10, padx=10)
        self.frame_controls.pack(side=tk.TOP, fill=tk.X)

        # File & Export
        self.btn_browse = tk.Button(self.frame_controls, text="📂 Input DOS File", command=self.load_file, bg="#3498db", fg="white", width=15)
        self.btn_browse.grid(row=0, column=0, padx=5, pady=2)
        
        self.btn_export = tk.Button(self.frame_controls, text="💾 Export PNG", command=self.export_png, bg="#27ae60", fg="white", width=15)
        self.btn_export.grid(row=1, column=0, padx=5, pady=2)

        # Step Size
        tk.Label(self.frame_controls, text="Zoom Step (eV):").grid(row=0, column=1, padx=10)
        self.entry_step = tk.Entry(self.frame_controls, width=7, justify='center')
        self.entry_step.insert(0, "1.0")
        self.entry_step.grid(row=1, column=1, padx=10)

        # Zoom Controls
        tk.Label(self.frame_controls, text="X-Axis Zoom").grid(row=0, column=2, columnspan=2)
        tk.Button(self.frame_controls, text="-", width=5, command=lambda: self.zoom("x", 1)).grid(row=1, column=2)
        tk.Button(self.frame_controls, text="+", width=5, command=lambda: self.zoom("x", -1)).grid(row=1, column=3)

        tk.Label(self.frame_controls, text="Y-Axis Zoom").grid(row=0, column=4, columnspan=2)
        tk.Button(self.frame_controls, text="-", width=5, command=lambda: self.zoom("y", 1)).grid(row=1, column=4)
        tk.Button(self.frame_controls, text="+", width=5, command=lambda: self.zoom("y", -1)).grid(row=1, column=5)

        # Reset
        self.btn_reset = tk.Button(self.frame_controls, text="🔄 Reset View", command=self.reset_view, bg="#e67e22", fg="white", width=12)
        self.btn_reset.grid(row=0, column=6, rowspan=2, padx=20)

        # --- Version & Credits (Placed next to Reset) ---
        self.info_text = "v0.1 | khai 2026\nai-slop by khai"
        self.lbl_info = tk.Label(self.frame_controls, text=self.info_text, font=("Arial", 8), fg="gray", justify=tk.LEFT)
        self.lbl_info.grid(row=0, column=7, rowspan=2, sticky="w")

        # --- Plot Area (Strict 27cm x 24cm) ---
        self.fig, self.ax = plt.subplots(figsize=(27/2.54, 24/2.54))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def get_step(self):
        try:
            return float(self.entry_step.get())
        except ValueError:
            return 1.0

    def zoom(self, axis, direction):
        step = self.get_step()
        if axis == "x":
            self.x_limit = max(0.1, self.x_limit + (step * direction))
        else:
            self.y_limit = max(0.1, self.y_limit + (step * direction))
        self.update_plot()

    def reset_view(self):
        self.x_limit = self.DEF_X
        self.y_limit = self.DEF_Y
        self.update_plot()

    def load_file(self):
        file_path = filedialog.askopenfilename(initialdir=self.last_dir)
        if not file_path: return

        self.last_dir = os.path.dirname(file_path)

        try:
            e_fermi = 0.0
            with open(file_path, 'r') as f:
                header = f.readline()
                match = re.search(r"EFermi\s*=\s*([\d\.-]+)", header)
                if match: e_fermi = float(match.group(1))

            raw_data = np.genfromtxt(file_path, skip_header=1)
            self.data_cache = {
                'energy': raw_data[:, 0] - e_fermi,
                'up': raw_data[:, 1],
                'dw': raw_data[:, 2] * -1
            }
            self.update_plot()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load: {e}")

    def update_plot(self):
        if self.data_cache is None: return

        self.ax.clear()
        self.ax.plot(self.data_cache['energy'], self.data_cache['up'], color='black', linewidth=1.5, label='SPIN ↑')
        self.ax.plot(self.data_cache['energy'], self.data_cache['dw'], color='red', linewidth=1.5, label='SPIN ↓')
        
        self.ax.axvline(x=0, color='blue', linestyle='--', linewidth=1.5)
        self.ax.axhline(0, color='black', linewidth=0.8)

        self.ax.set_xlim(-self.x_limit, self.x_limit)
        self.ax.set_ylim(-self.y_limit, self.y_limit)
        
        self.ax.set_xlabel('Energy (E - Ef) [eV]')
        self.ax.set_ylabel('DOS (States/eV)')
        self.ax.legend(loc='upper right', frameon=False)
        self.ax.tick_params(direction='out')
        
        self.fig.tight_layout()
        self.canvas.draw()

    def export_png(self):
        if self.data_cache is None:
            messagebox.showwarning("Warning", "No data to export!")
            return
        
        file_path = filedialog.asksaveasfilename(
            initialdir=self.last_dir,
            defaultextension=".png", 
            filetypes=[("PNG files", "*.png")]
        )
        if file_path:
            self.fig.savefig(file_path, dpi=300)
            messagebox.showinfo("Success", f"Plot saved to:\n{file_path}")

if __name__ == "__main__":
    root = tk.Tk()
    app = DOSPlotterApp(root)
    root.mainloop()
