# QE-py-quickplotters

This is a repo of the vibe-coded python scripts I have made to save time on plotting the data for my undergraduate final year project, that is using quantum espresso.

The python scripts expect that you would use qe-file-gen.py to generate these files, however most are compatible with whatever you name the files are; except for PDOS data files, it must be in the format of `(element)_(orbital)_orbitals.dat`, for example, `Ca_p_orbitals.dat` (without _s,p,d,f_ as it will automatically label it).

All these files and calculations were formatted to the project, so if you have custom commands, custom way to do the input files, then please edit them later or manually make them

DOS and PDOS assumes you are using `nspin = 2` for your input files, it will still render 1 spin but will show both positive y and negative y

## requirements

These python scripts assume that you may have these modules installed;
- tkinter - gui
- matplotlib, numpy, pandas - the maths stuff
- regex, re, os, dataclasses, typing, warning - the back working stuff

## File overview

1) `qe-file-gen.py` - automatically generates files (from scf -> bands)
2) `extract_sym.py` - extracts high symmetry points from bands.out file (unnecessary)
3) `dosplot-gui.py` - automatically plots total DOS
4) `pdosplot-gui.py` - automatically plots PDOS
5) `bands-gui.py` - automatically plots bands structure
6) `optic-spectra-gui.py` - automatically plots UV-Vis data (caution: the formula for calculating may be wrong, not sure)
7) `bandgap-dos-detect-gui.py` - an automatic (and manual) band gap detector by dos plot (chemical descriptors in reference to fermi energy, PLEASE do the descriptors by yourself - absolute value)
8) `bandgap-bands-detect-gui.py` - an automatic (and manual) band gap detector by bands structure (same same, descriptors do it manually)
9) `bandsCOMPARE-gui.py` - automatically plots and compares two band structures with DOS on the side
10) `Chi-visual-gui.py` - testing file, to preview Im($\chi$) of the data file with unit cell volume needed (caution: may be innacurate)
11) `run-full.ps1` - a powershell script to run scf to bands automatically (the PDOS auto organize does not work.)

The `extract_sym.ps1` and its similar python file does the same function.

for the qe-file-gen.py, this does not have a GUI, so you have to input the parameters yourself following the steps in the python script. Also, to disable some parameters, you may have to go to the "generation engine" and comment "!" on whichever you want to disable. (hopefully I may or may not make a GUI for this)

for optic-spectra-gui.py, it expects you to put in ~.plot_Chi.dat and ~.plot_S.dat. The equation for absorption used for that is by using

$$ \alpha(\omega) = \sqrt{2} \frac{\omega_{osc}}{c} \left( \sqrt{\varepsilon_r^2(\omega)-\varepsilon_i^2(\omega)}-\varepsilon_r(\omega) \right)^{1/2} $$

Which in the optic spectra plot, it plots;

$$ \alpha(\chi) = \sqrt{2} \frac{S}{c} \left( \sqrt{Re(\chi)^2-Im(\chi)^2}-Re(\chi) \right)^{1/2} $$

Again, the optic spectra may or may not show the correct plotting as based on this formula, might be a genuine mistake on my behalf, so use it with caution. 

However, you can always set to Re, Im, oscillation strength or the absoprtion. The other 3 excluding absorption should be fine, and that it plots both Re and Chi in total vectors (there were 3 vectors in xx yy zz for the Chi plot, therefore this plots total of it).
