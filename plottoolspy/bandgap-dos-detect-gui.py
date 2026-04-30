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
        
        # [NEW] State for metallic peak selection
        self.left_peaks = []
        self.right_peaks = []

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

        # --- [NEW] Peak Selection Parameters ---
        tk.Label(self.frame_controls, text="Left Peak #", font=("Arial", 8)).grid(row=2, column=0, padx=2, pady=5, sticky="e")
        self.spin_left = tk.Spinbox(self.frame_controls, from_=1, to=1, width=4, justify='center', font=("Arial", 9))
        self.spin_left.grid(row=3, column=0, padx=5, pady=5, sticky="e")

        tk.Label(self.frame_controls, text="Right Peak #", font=("Arial", 8)).grid(row=2, column=1, padx=2, pady=5, sticky="e")
        self.spin_right = tk.Spinbox(self.frame_controls, from_=1, to=1, width=4, justify='center', font=("Arial", 9))
        self.spin_right.grid(row=3, column=1, padx=5, pady=5, sticky="e")

        # --- [NEW] Manual/Auto Toggle ---
        self.manual_var = tk.BooleanVar(value=False)
        self.chk_manual = tk.Checkbutton(self.frame_controls, text="Manual Mode", variable=self.manual_var, command=self._toggle_mode, font=("Arial", 9))
        self.chk_manual.grid(row=2, column=2, columnspan=2, sticky="w")

        # Manual selection state
        self._manual_selecting = False
        self._drag_x0 = None
        self._temp_span = None

        # --- [NEW] Band Gap & Chemical Descriptors UI ---
        # Row 2: Gap, HOMO, LUMO
        self.lbl_gap = tk.Label(self.frame_controls, text="Gap: -- eV", font=("Arial", 9, "bold"), fg="#e74c3c", width=14, anchor="w")
        self.lbl_gap.grid(row=2, column=8, padx=3, sticky="w")
        
        self.lbl_homo = tk.Label(self.frame_controls, text="HOMO: --", font=("Arial", 8), fg="#2980b9", width=11, anchor="w")
        self.lbl_homo.grid(row=2, column=9, padx=3, sticky="w")
        
        self.lbl_lumo = tk.Label(self.frame_controls, text="LUMO: --", font=("Arial", 8), fg="#27ae60", width=11, anchor="w")
        self.lbl_lumo.grid(row=2, column=10, padx=3, sticky="w")

        # Row 3: Detect button + Chemical descriptors
        self.btn_gap = tk.Button(self.frame_controls, text="🔍 Detect Gap", command=self.detect_bandgap, bg="#8e44ad", fg="white", width=12)
        self.btn_gap.grid(row=3, column=8, padx=3, sticky="w")
        
        self.lbl_hardness = tk.Label(self.frame_controls, text="η: -- eV", font=("Arial", 8), fg="#8e44ad", width=10, anchor="w")
        self.lbl_hardness.grid(row=3, column=9, padx=3, sticky="w")
        
        self.lbl_potential = tk.Label(self.frame_controls, text="μ: -- eV", font=("Arial", 8), fg="#8e44ad", width=10, anchor="w")
        self.lbl_potential.grid(row=3, column=10, padx=3, sticky="w")
        
        # Row 4: Electrophilicity
        self.lbl_electro = tk.Label(self.frame_controls, text="ω: -- eV", font=("Arial", 8), fg="#8e44ad", width=10, anchor="w")
        self.lbl_electro.grid(row=4, column=9, padx=3, sticky="w")

        # --- Plot Area (Strict 27cm x 24cm) ---
        self.fig, self.ax = plt.subplots(figsize=(27/2.54, 24/2.54))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root)
        
        # Canvas mouse bindings
        self.canvas.mpl_connect('button_press_event', self._on_mouse_press)
        self.canvas.mpl_connect('motion_notify_event', self._on_mouse_move)
        self.canvas.mpl_connect('button_release_event', self._on_mouse_release)
        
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
            
            # Handle 2-column (non-spin) and 3+ column (spin-polarized) DOS files
            if raw_data.ndim < 2:
                raise ValueError("DOS file must have at least 2 columns (Energy, DOS)")
            
            energy = raw_data[:, 0] - e_fermi
            if raw_data.shape[1] >= 3:
                up = raw_data[:, 1]
                dw = raw_data[:, 2] * -1
            else:  # 2 columns: Energy + Single DOS
                up = raw_data[:, 1]
                dw = np.zeros_like(up)
                
            self.data_cache = {'energy': energy, 'up': up, 'dw': dw}
            
            self.update_plot()
            if not self.manual_var.get():
                self.detect_bandgap(popup=False)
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

    # --- [NEW] Toggle & Manual Selection Callbacks ---
    def _toggle_mode(self):
        is_manual = self.manual_var.get()
        state = tk.DISABLED if is_manual else tk.NORMAL
        self.btn_gap.config(state=state)
        self.spin_left.config(state=state)
        self.spin_right.config(state=state)
        
        if is_manual:
            self.lbl_gap.config(text="Drag on plot to select gap", fg="#8e44ad")
            self._clear_descriptors()
            self.update_plot()
        else:
            self.lbl_gap.config(text="Gap: -- eV", fg="#e74c3c")
            self._clear_descriptors()
            self.detect_bandgap(popup=False)

    def _clear_descriptors(self):
        """Reset all descriptor labels to default state."""
        self.lbl_homo.config(text="HOMO: --")
        self.lbl_lumo.config(text="LUMO: --")
        self.lbl_hardness.config(text="η: -- eV")
        self.lbl_potential.config(text="μ: -- eV")
        self.lbl_electro.config(text="ω: -- eV")

    def _update_descriptors(self, homo, lumo):
        """Calculate and display chemical descriptors from HOMO/LUMO values."""
        # Update HOMO/LUMO labels (x-axis values as-is)
        self.lbl_homo.config(text=f"HOMO: {homo:.3f}")
        self.lbl_lumo.config(text=f"LUMO: {lumo:.3f}")
        
        # Calculate descriptors using conceptual DFT formulas
        gap = lumo - homo
        if gap > 1e-6:  # Avoid division by zero
            hardness = gap / 2.0                    # η = (LUMO - HOMO) / 2
            potential = -(lumo + homo) / 2.0        # μ = -(LUMO + HOMO) / 2
            electrophilicity = (potential ** 2) / (2 * hardness)  # ω = μ² / 2η
            
            self.lbl_hardness.config(text=f"η: {hardness:.3f} eV")
            self.lbl_potential.config(text=f"μ: {potential:.3f} eV")
            self.lbl_electro.config(text=f"ω: {electrophilicity:.3f} eV")
        else:
            # Metallic or invalid case
            self.lbl_hardness.config(text="η: -- eV")
            self.lbl_potential.config(text="μ: -- eV")
            self.lbl_electro.config(text="ω: -- eV")

    def _on_mouse_press(self, event):
        if not self.manual_var.get() or event.inaxes != self.ax or event.button != 1 or event.xdata is None or self.data_cache is None:
            return
        self._manual_selecting = True
        self._drag_x0 = event.xdata

    def _on_mouse_move(self, event):
        if not self._manual_selecting or event.inaxes != self.ax or event.xdata is None:
            return
        x1 = self._drag_x0
        x2 = event.xdata
        if self._temp_span is not None:
            self._temp_span.remove()
        self._temp_span = self.ax.axvspan(x1, x2, color='cyan', alpha=0.3)
        self.canvas.draw_idle()

    def _on_mouse_release(self, event):
        if not self._manual_selecting:
            return
        self._manual_selecting = False
        if self._temp_span is not None:
            self._temp_span.remove()
            self._temp_span = None

        if event.inaxes != self.ax or event.button != 1 or event.xdata is None or self.data_cache is None:
            self.canvas.draw_idle()
            return

        x1 = self._drag_x0
        x2 = event.xdata
        homo, lumo = sorted([x1, x2])  # HOMO ≤ LUMO by definition
        gap = lumo - homo
        self.lbl_gap.config(text=f"Gap: {gap:.3f} eV", fg="#2980b9")

        # Update chemical descriptors using x-axis values directly
        self._update_descriptors(homo, lumo)

        # Redraw base plot and apply permanent manual visuals
        self.update_plot()
        self._draw_gap_visuals(homo, lumo, is_metal=True)

    # --- Gradient-Based Onset Detector ---
    def _find_band_onsets(self, energy, dos, side='right'):
        mask = energy >= 0 if side == 'right' else energy <= 0
        e, d = energy[mask], dos[mask]
        
        # Sort to scan outward from Fermi level (0)
        idx_order = np.argsort(e) if side == 'right' else np.argsort(-e)
        e_scan, d_scan = e[idx_order], d[idx_order]

        # Light smoothing to suppress numerical noise before gradient
        if len(d_scan) > 5:
            kernel = np.ones(5) / 5.0
            d_smooth = np.convolve(d_scan, kernel, mode='valid')
            e_smooth = e_scan[2:-2]
        else:
            d_smooth, e_smooth = d_scan, e_scan

        grad = np.gradient(d_smooth, e_smooth)
        max_grad = np.max(grad) if len(grad) > 0 else 0
        if max_grad <= 0: return []

        # Onset threshold: 10% of the steepest rise in this region
        thresh = 0.1 * max_grad
        
        onsets = []
        in_rise = False
        for i, g in enumerate(grad):
            if g > thresh and not in_rise:
                onsets.append(e_smooth[i])
                in_rise = True
            elif g < thresh * 0.3:
                in_rise = False

        # Convert left-side energies back to negative
        if side == 'left':
            onsets = [-abs(val) for val in onsets]
        return onsets

    # --- Automatic Band Gap Detection + Visual Feedback ---
    def detect_bandgap(self, popup=True):
        if self.data_cache is None:
            if popup: messagebox.showwarning("Warning", "Load a file first!")
            return

        energy = self.data_cache['energy']
        dos_up = self.data_cache['up']
        dos_dw = self.data_cache['dw']
        total_dos = dos_up - dos_dw

        if total_dos.size == 0 or np.max(total_dos) == 0:
            self.lbl_gap.config(text="Gap: -- eV", fg="#e74c3c")
            self._clear_descriptors()
            return

        # Dynamic threshold for baseline/metal check
        threshold = max(0.01, np.max(total_dos) * 0.005)
        fermi_idx = np.argmin(np.abs(energy))
        is_metal = total_dos[fermi_idx] > threshold

        # Detect onsets using gradient check
        self.left_peaks = self._find_band_onsets(energy, total_dos, side='left')
        self.right_peaks = self._find_band_onsets(energy, total_dos, side='right')

        # Update spinbox limits to match detected peaks
        self.spin_left.config(from_=1, to=max(1, len(self.left_peaks)))
        self.spin_right.config(from_=1, to=max(1, len(self.right_peaks)))

        if not is_metal:
            # Standard insulator/semiconductor logic
            mask_vbm = (energy <= 0) & (total_dos > threshold)
            vbm = np.max(energy[mask_vbm]) if np.any(mask_vbm) else 0.0
            mask_cbm = (energy >= 0) & (total_dos > threshold)
            cbm = np.min(energy[mask_cbm]) if np.any(mask_cbm) else 0.0
            gap = cbm - vbm
            homo, lumo = vbm, cbm  # For descriptor calculations
        else:
            # Metallic: Use user-selected peak onsets via spinboxes
            try:
                l_idx = int(self.spin_left.get()) - 1
                r_idx = int(self.spin_right.get()) - 1
                l_idx = np.clip(l_idx, 0, len(self.left_peaks) - 1)
                r_idx = np.clip(r_idx, 0, len(self.right_peaks) - 1)

                vbm = self.left_peaks[l_idx] if self.left_peaks else 0.0
                cbm = self.right_peaks[r_idx] if self.right_peaks else 0.0
                gap = abs(vbm) + abs(cbm)
                homo, lumo = vbm, cbm  # For descriptor calculations
            except Exception:
                vbm, cbm, gap = 0.0, 0.0, 0.0
                homo = lumo = 0.0

        self.lbl_gap.config(text=f"Gap: {gap:.3f} eV", fg="#e74c3c")
        
        # Update chemical descriptors using x-axis values directly
        self._update_descriptors(homo, lumo)
        
        # Draw visual markers on the plot for selected peaks
        self._draw_gap_visuals(vbm, cbm, is_metal)
        
        if popup:
            mode = "Feature Gap (Metallic)" if is_metal else "Standard Gap"
            messagebox.showinfo("Band Gap Detection", 
                                f"Detected Band Gap: {gap:.3f} eV\n"
                                f"Mode: {mode}\n"
                                f"HOMO: {homo:.3f} | LUMO: {lumo:.3f}\n"
                                f"η: {self.lbl_hardness.cget('text').split(': ')[1]}\n"
                                f"μ: {self.lbl_potential.cget('text').split(': ')[1]}\n"
                                f"ω: {self.lbl_electro.cget('text').split(': ')[1]}")

    # --- Visual Feedback: Draw selected peak markers and gap region ---
    def _draw_gap_visuals(self, vbm, cbm, is_metal):
        """Draw vertical lines at VBM/CBM and shade the gap region on the plot."""
        # Shade the gap region between VBM and CBM
        if vbm != 0 or cbm != 0:
            self.ax.axvspan(vbm, cbm, color='yellow', alpha=0.15, label='Gap Region')
        
        # Draw vertical dashed lines at the selected peak positions
        if vbm != 0:
            self.ax.axvline(x=vbm, color='green', linestyle=':', linewidth=2, label='Selected VBM' if not hasattr(self, '_vbm_drawn') else "")
            self._vbm_drawn = True
        if cbm != 0:
            self.ax.axvline(x=cbm, color='orange', linestyle=':', linewidth=2, label='Selected CBM' if not hasattr(self, '_cbm_drawn') else "")
            self._cbm_drawn = True
        
        # Refresh legend to include new markers (only if they exist)
        if vbm != 0 or cbm != 0:
            self.ax.legend(loc='upper right', frameon=False)
        
        self.canvas.draw()

if __name__ == "__main__":
    root = tk.Tk()
    app = DOSPlotterApp(root)
    root.mainloop()