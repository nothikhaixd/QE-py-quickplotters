import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

def calculate_physics(energy, re_chi, im_chi, volume_au):
    HC = 1239.84 # eV * nm
    mask = energy > 0.05 # Filter out zero/low energy
    e, r, i = energy[mask], re_chi[mask], im_chi[mask]
    
    # 1. Convert Chi to Epsilon using Unit Cell Volume (bohr^3)
    eps1 = 1 + (4 * np.pi / volume_au) * r
    eps2 = (4 * np.pi / volume_au) * i
    
    # 2. Complex Refractive Index (k)
    k = np.sqrt((np.sqrt(eps1**2 + eps2**2) - eps1) / 2)
    
    # 3. Alpha in 10^5 cm^-1 (Matches your image Y-axis)
    wavelength = HC / e
    alpha_cm = (4 * np.pi * k / wavelength) * 1e7
    return wavelength, alpha_cm / 1e5

class ResearchPlotter:
    def __init__(self, root):
        self.root = root
        self.root.title("QE Optical Analyzer")
        self.root.geometry("900x700")
        self.styles = [{'c': 'k', 'm': 'o'}, {'c': 'r', 'm': 's'}, {'c': 'b', 'm': '^'}, {'c': 'm', 'm': 'v'}]
        self.style_idx = 0
        
        # Setup GUI
        frame = tk.Frame(root, pady=10)
        frame.pack(side=tk.TOP, fill=tk.X)
        tk.Button(frame, text="Add QE Chi File", command=self.add_data).pack(side=tk.LEFT, padx=10)
        tk.Button(frame, text="Clear", command=self.clear).pack(side=tk.LEFT, padx=10)
        
        self.fig, self.ax = plt.subplots(figsize=(6, 5), dpi=100)
        self.format_plot()
        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def format_plot(self):
        self.ax.set_xlabel("Wavelength / nm", fontsize=11)
        self.ax.set_ylabel(r"Absorption Coefficients / $\times 10^5$ cm$^{-1}$", fontsize=11)
        self.ax.tick_params(direction='in', top=True, right=True)
        self.ax.set_xlim(100, 1000)
        self.ax.set_ylim(0, 4)

    def add_data(self):
        path = filedialog.askopenfilename()
        if not path: return
        vol = simpledialog.askfloat("Input", "Unit Cell Volume (bohr^3):", initialvalue=1000.0)
        
        try:
            raw = []
            with open(path, 'r') as f:
                for line in f:
                    if 'chi_1_1' in line: # Or chi_average
                        p = line.split('=')[-1].split()
                        raw.append([float(p[0]), float(p[1]), float(p[2])])
            
            df = pd.DataFrame(raw, columns=['E', 'Re', 'Im'])
            x, y = calculate_physics(df['E'].values, df['Re'].values, df['Im'].values, vol)
            
            s = self.styles[self.style_idx % 4]
            self.ax.plot(x, y, color=s['c'], marker=s['m'], markersize=3, 
                         label=path.split('/')[-1], linewidth=0.8, markevery=5)
            self.ax.legend(frameon=True, edgecolor='black', fontsize=9)
            self.canvas.draw()
            self.style_idx += 1
        except Exception as e: messagebox.showerror("Error", str(e))

    def clear(self):
        self.ax.clear()
        self.format_plot()
        self.style_idx = 0
        self.canvas.draw()

if __name__ == "__main__":
    tk.Tk().withdraw() # Hide root for now
    ResearchPlotter(tk.Tk()).root.mainloop()
