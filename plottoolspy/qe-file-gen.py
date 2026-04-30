#/      \____/      \____/      \____/      \____/      \____/      \____/      \____/
#\      /    \      /    \      /    \      /    \      /    \      /    \      /    \
# \____/      \____/      \____/      \____/      \____/      \____/      \____/      \_
# /    \      /    \      /    \      /    \      /    \      /    \      /    \      /
#/      \____/      \____/      \____/      \____/      \____/      \____/      \____/


#  ██████╗    ███████╗       ███████╗██╗██╗     ███████╗     ██████╗ ███████╗███╗   ██╗
# ██╔═══██╗   ██╔════╝       ██╔════╝██║██║     ██╔════╝    ██╔════╝ ██╔════╝████╗  ██║
# ██║   ██║   █████╗         █████╗  ██║██║     █████╗      ██║  ███╗█████╗  ██╔██╗ ██║
# ██║▄▄ ██║   ██╔══╝         ██╔══╝  ██║██║     ██╔══╝      ██║   ██║██╔══╝  ██║╚██╗██║
# ╚██████╔╝██╗███████╗██╗    ██║     ██║███████╗███████╗    ╚██████╔╝███████╗██║ ╚████║
#  ╚══▀▀═╝ ╚═╝╚══════╝╚═╝    ╚═╝     ╚═╝╚══════╝╚══════╝     ╚═════╝ ╚══════╝╚═╝  ╚═══╝

# SCRIPT AUTHOR  : KHAIRIN ZAINURIN
# VERSION        : 0.1 (prototype)

# this script uses the QE 7.5.1 github fork with Windows Binaries, 
# so this generator is tailored on that version. 
#
# you may need to adjust the paths and parameters if you are using a 
# different version of QE.

# list of how this file organisation works:
# file input prefix 
# - TYPE       =  (STEP NO.) + (SHORT FORM OF CALCULATION) + PREFIX + VERSION
# - SCF        =       2                    s                $PREFIX    -$V
# - NSCF       =       3                    n                $PREFIX    -$V
# - DOS        =       4                    d                $PREFIX    -$V
# - PDOS       =       5                    p                $PREFIX    -$V
# - PW BANDS   =       6                    b                $PREFIX    -$V 
# - BANDS      =       7                    b                $PREFIX    -$V
#
# for vc-relax and relax, please do manually before running full run.



import os
from datetime import datetime

#╔══════════════════════════════════════════════════════════════════════╗#
#║     1. GENERAL CONFIGURATION                                         ║#
#╚══════════════════════════════════════════════════════════════════════╝#
PREFIX_BASE = "unit-PBEsol+U-trial"
VERSION     = 2
OUTDIR      = "out-Ufind"
PSEUDO_DIR  = "pseudo"

#╔══════════════════════════════════════════════════════════════════════╗#
#║     2. ATOMIC SPECIES & PSEUDOPOTENTIALS BLOCK                       ║#
#╚══════════════════════════════════════════════════════════════════════╝#
ATOMIC_SPECIES_BLOCK = """

Ti   47.86700  Ti.pbesol-spn-kjpaw_psl.1.0.0.UPF
O    15.99940  O.pbesol-n-kjpaw_psl.1.0.0.UPF

"""
#╔══════════════════════════════════════════════════════════════════════╗#
#║     3. ATOMIC POSITIONS BLOCK (Units in Angstrom)                    ║#
#╚══════════════════════════════════════════════════════════════════════╝#
ATOMIC_POSITIONS_BLOCK = """

Ti              -0.0030184693       -0.0031423110       -0.0921006152
Ti               1.8811097543        1.8802893268        4.6941982040
Ti              -0.0035045256        1.8803656210        2.3028148672
Ti               1.8801702251       -0.0034507011        7.0874894994
O               -0.0031083869       -0.0041063629        1.8965273826
O                1.8807828124        1.8811837601        6.6820046545
O               -0.0042355500        1.8803882940        4.2888540474
O                1.8814524642       -0.0033231067        9.0726208504
O                1.8817896970        1.8802667174        2.7099239749
O               -0.0046399448       -0.0030559217        7.4959085340
O                1.8804944216       -0.0041500184        5.1029995614
O               -0.0034496734        1.8812480481        0.3180476591

"""

#╔══════════════════════════════════════════════════════════════════════╗#
#║     4. HUBBARD BLOCK (QE 7.5 SYNTAX)                                 ║#
#╚══════════════════════════════════════════════════════════════════════╝#
HUBBARD_BLOCK = """

HUBBARD (ortho-atomic)
U Ti-3d 9.22695
J Ti-3d 1.0
J O-2p  1.0

"""

#╔══════════════════════════════════════════════════════════════════════╗#
#║     5. LATTICE & SYSTEM PARAMETERS                                   ║#
#╚══════════════════════════════════════════════════════════════════════╝#
#------------------------------------------------------------------------#
#                           CONTROL

CONTROL_PARAMS = {
    # LIMITS
    "forc_conv_thr"                : 1.00000e-03,
    "etot_conv_thr"                : 1.00000e-04,
    "max_seconds"                  : 1728000,
    "nstep"                        : 200,

    # USAGE
    "disk_io"                      : "low",
    "verbosity"                    : "high",
    "restart_mode"                 : "from_scratch",

}

#------------------------------------------------------------------------#
#                           SYSTEM
SYSTEM_PARAMS = {
    # LATTTICE AND ATOMS
    "a"                            : 3.771799234893248,
    "b"                            : 3.770401236932195,
    "c"                            : 9.571519023294304,
    "ibrav"                        : 6,
    "nat"                          : 12,
    "ntyp"                         : 2,

    # CUTOFF PARAMS
    "ecutrho"                      : 600,
    "ecutwfc"                      : 60,
    "ecutfock"                     : 60,


    # DFT PARAMS
    "input_dft"                    : "'pbesol'",
    "nqx1"                         : 1,
    "nqx2"                         : 1,
    "nqx3"                         : 1,
    "x_gamma_extrapolation"        : ".true.",
    "exxdiv_treatment"             : "gygi-baldereschi",

    # DEGAUSS PARAMS
    "degauss"                      : 1.00000e-02,
    "occupations"                  :"smearing",
    "smearing"                     : "gaussian",

    # SPIN AND MAGNETIZATION
    "starting_magnetization(1)"    : 2.00000e-01,
    "tot_magnetization"            : 0.0,
    "nbnd"                         : 125,
    "nspin"                        : 2,
    "vdw_corr"                     : "dft-d3",
    "lspinorb"                     : ".true.",
    "noncolin"                     : ".true.",

    # HUBBARD PARAMETERS (QE 6.4 SYNTAX)
    "lda_plus_u"                  : ".true.",
    "Hubbard_U(1)"                : 8.116595,
    "Hubbard_J(1,1)"              : 1.0,
    "Hubbard_J(2,1)"              : 1.0
}

#------------------------------------------------------------------------#
#                           ELECTRONS
ELECTRONS_PARAMS = {
    # CONVERGENCE
    "conv_thr"                     : 1.0000e-6,
    "electron_maxstep"             : 200,
    "mixing_beta"                  : 0.4,
}

#╔══════════════════════════════════════════════════════════════════════╗#
#║     6. K POINTS BLOCK                                                ║#
#╚══════════════════════════════════════════════════════════════════════╝#

K_SCF   = "6 6 6 0 0 0"

K_NSCF  = "9 9 9 0 0 0"

K_BANDS_BLOCK = """8
  0.0000000000     0.0000000000    0.0000000000 20 !GAMMA
 -0.0000000000     0.5000000000   -0.0000000000 10 !X
 -0.0000000000     0.4999800000    0.5000300000 30 !R
 -0.0000000000    -0.0000000000    0.5000000000 20 !Z
  0.0000000000     0.0000000000    0.0000000000 25 !GAMMA
  0.5000000000     0.5000000000   -0.0000000000 10 !M
  0.4999600000     0.5000200000    0.4999100000 10 !A
 -0.0000000000    -0.000000000     0.5000000000 10 !Z
"""














# -----|||---------------BACKBONE--------------------------------|||-----#

#╔══════════════════════════════════════════════════════════════════════╗#
#║     GENERATION ENGINE                                                ║#
#╚══════════════════════════════════════════════════════════════════════╝#

# Format: 2024-05-22
DATE_NOW = datetime.now().strftime("%Y-%m-%d")

# Format: 2024-05-22_14-30
TIME_NOW = datetime.now().strftime("%H: %M")


def write_file(name, content):
    with open(name, 'w') as f:
        f.write(content.strip())
    print(f"Generated: {name}")

# Filename logic: {step}{first_letter}{prefix_base}-{version}.in
fn = lambda step, char: f"{step}{char}{PREFIX_BASE}-{VERSION}.in"

# Base PW template
pw_base = f"""

!   ____    ______      _____ ______ _   _   _____   _    _ _   _ 
!  / __ \  |  ____|    / ____|  ____| \ | | |  __ \ | |  | |  \ | |
! | |  | | | |__      | |  __| |__  |  \| | | |__)  | |  | |   \| |
! | |  | | |  __|     | | |_ |  __| | . ` | |  _  / | |  | |  . ` |
! | |__| |_| |____ _  | |__| | |____| |\  | | | \ \ | |__| |  |\  |
!  \___\_(_)______(_)  \_____|______|_| \_| |_|  \_ \ \____/|_| \_|

! AUTOMATICALLY GENERATED FROM qe-file-gen.py
! SCRIPT AUTHOR: Khairin Zainurin
! VERSION: 0.1 (PROTOTYPE)
! DATE CREATED: {DATE_NOW} {TIME_NOW}


!-----------------------------------------------------------------------!
!||       NOTES                                                       ||!
!-----------------------------------------------------------------------!

! put your notes here.
! this input file has been automatically generated by a Python script.
! please review and edit as necessary before running the calculation.

!-----------------------------------------------------------------------!
!||       CONTROL                                                     ||!
!-----------------------------------------------------------------------!
&CONTROL
    prefix = '{PREFIX_BASE}'

!-----------------------------------------------------------------------!
!||       LIMITS                                                      ||!
!-----------------------------------------------------------------------!
    forc_conv_thr       = {CONTROL_PARAMS['forc_conv_thr']}
    !etot_conv_thr      = {CONTROL_PARAMS['etot_conv_thr']}
    max_seconds         = {CONTROL_PARAMS['max_seconds']}
    nstep               = {CONTROL_PARAMS['nstep']}

!-----------------------------------------------------------------------!
!||       DIRECTORY                                                   ||!
!-----------------------------------------------------------------------!
    outdir              = '{OUTDIR}'
    pseudo_dir          = '{PSEUDO_DIR}'

!-----------------------------------------------------------------------!
!||       USAGE (IMPORTANT)                                           ||!
!-----------------------------------------------------------------------!
    verbosity           = '{CONTROL_PARAMS['verbosity']}'
    disk_io             = '{CONTROL_PARAMS['disk_io']}'
    restart_mode        = '{CONTROL_PARAMS['restart_mode']}'
/



!-----------------------------------------------------------------------!
!||       LATTICE AND ATOM                                            ||!
!-----------------------------------------------------------------------!
&SYSTEM
    a                           = {SYSTEM_PARAMS['a']}
    b                           = {SYSTEM_PARAMS['b']}
    c                           = {SYSTEM_PARAMS['c']}
    ibrav                       = {SYSTEM_PARAMS['ibrav']}
    nat                         = {SYSTEM_PARAMS['nat']}
    ntyp                        = {SYSTEM_PARAMS['ntyp']}

!-----------------------------------------------------------------------!
!||       DEGAUSS PARAMETERS                                          ||!
!-----------------------------------------------------------------------!
    degauss                     = {SYSTEM_PARAMS['degauss']}
    occupations                 = {SYSTEM_PARAMS['occupations']}
    smearing                    = {SYSTEM_PARAMS['smearing']}

!-----------------------------------------------------------------------!
!||       CUTOFF PARAMETERS                                           ||!
!-----------------------------------------------------------------------!
    ecutrho                     = {SYSTEM_PARAMS['ecutrho']}
    ecutwfc                     = {SYSTEM_PARAMS['ecutwfc']}
    ecutfock                    = {SYSTEM_PARAMS['ecutfock']}

!-----------------------------------------------------------------------!
!||       DFT PARAMETERS                                              ||!
!-----------------------------------------------------------------------!
    input_dft                   = {SYSTEM_PARAMS['input_dft']}
    !nqx1                        = {SYSTEM_PARAMS['nqx1']}
    !nqx2                        = {SYSTEM_PARAMS['nqx2']}
    !nqx3                        = {SYSTEM_PARAMS['nqx3']}
    !x_gamma_extrapolation       = {SYSTEM_PARAMS['x_gamma_extrapolation']}
    !exxdiv_treatment            = {SYSTEM_PARAMS['exxdiv_treatment']}

!-----------------------------------------------------------------------!
!||       SPIN AND MAGNET                                             ||!
!-----------------------------------------------------------------------!
    starting_magnetization(1)   = {SYSTEM_PARAMS['starting_magnetization(1)']}
    !tot_magnetization           = {SYSTEM_PARAMS['tot_magnetization']}
    nspin                       = {SYSTEM_PARAMS['nspin']}
    nbnd                        = {SYSTEM_PARAMS['nbnd']}
    !vdw_corr                    = {SYSTEM_PARAMS['vdw_corr']}
    !lspinorb                    = {SYSTEM_PARAMS['lspinorb']}
    !noncolin                    =  {SYSTEM_PARAMS['noncolin']}

!-----------------------------------------------------------------------!
!||       HUBBARD PARAMETERS (QE 6.4 SYNTAX)                          ||!
!-----------------------------------------------------------------------!
    !lda_plus_u                  = {SYSTEM_PARAMS['lda_plus_u']}
    !Hubbard_U(1)                = {SYSTEM_PARAMS['Hubbard_U(1)']}
    !Hubbard_J(1,1)              = {SYSTEM_PARAMS['Hubbard_J(1,1)']}
    !Hubbard_J(2,1)              = {SYSTEM_PARAMS['Hubbard_J(2,1)']}
/

!-----------------------------------------------------------------------!
!||       POT AND WFC (START / FILE)                                  ||!
!-----------------------------------------------------------------------!
&ELECTRONS

!-----------------------------------------------------------------------!
!||       CONVERGENCE                                                 ||!
!-----------------------------------------------------------------------!
    conv_thr                    = {ELECTRONS_PARAMS['conv_thr']}
    electron_maxstep            = {ELECTRONS_PARAMS['electron_maxstep']}
    mixing_beta                 = {ELECTRONS_PARAMS['mixing_beta']}

/

&IONS
    ion_dynamics                = "bfgs"
/

&CELL
/

ATOMIC_SPECIES
{ATOMIC_SPECIES_BLOCK.strip()}

ATOMIC_POSITIONS {{angstrom}}
{ATOMIC_POSITIONS_BLOCK.strip()}


!-----------------------------------------------------------------------!
!||       HUBBARD CARD                                                ||!
!-----------------------------------------------------------------------!
{HUBBARD_BLOCK.strip()}



"""

# =============================================================================
# GENERATION EXECUTION (Steps 2-7)
# =============================================================================

# STEP 2: SCF (atomic / atomic+random)
scf_electrons = "&ELECTRONS\n    startingpot = 'atomic'\n    startingwfc = 'atomic+random'"
scf_text = pw_base.replace("&CONTROL", "&CONTROL\n    calculation = 'scf'")
scf_text = scf_text.replace("&ELECTRONS", scf_electrons)
write_file(fn(2, 's'), scf_text + f"\n\nK_POINTS {{automatic}}\n{K_SCF}")

# STEP 3: NSCF (file / atomic+random)
nscf_electrons = "&ELECTRONS\n    startingpot = 'file'\n    startingwfc = 'atomic+random'"
nscf_text = pw_base.replace("&CONTROL", "&CONTROL\n    calculation = 'nscf'")
nscf_text = nscf_text.replace("&ELECTRONS", nscf_electrons)
write_file(fn(3, 'n'), nscf_text + f"\n\nK_POINTS {{automatic}}\n{K_NSCF}")

# STEP 4: DOS
write_file(fn(4, 'd'), f"&DOS\n    prefix='{PREFIX_BASE}',\n    outdir='{OUTDIR}',\n    fildos='dos-{PREFIX_BASE}.dat',\n    Emin=-50,\n    Emax=50,\n    DeltaE=0.01\n/")

# STEP 5: PDOS
write_file(fn(5, 'p'), f"&PROJWFC\n    prefix='{PREFIX_BASE}',\n    outdir='{OUTDIR}',\n    filpdos='pdos-{PREFIX_BASE}',\n    Emin=-50,\n    Emax=50,\n    DeltaE=0.01,\n    degauss=0.01\n/")

# STEP 6: BANDS (PW) (file / file)
bands_electrons = "&ELECTRONS\n    startingpot = 'file'\n    startingwfc = 'file'"
bands_text = pw_base.replace("&CONTROL", "&CONTROL\n    calculation = 'bands'")
bands_text = bands_text.replace("&ELECTRONS", bands_electrons)
write_file(fn(6, 'b'), bands_text + f"\n\nK_POINTS {{crystal_b}}\n{K_BANDS_BLOCK}")

# STEP 7: BANDS.X
write_file(fn(7, 'b'), f"&bands\n    prefix='{PREFIX_BASE}',\n    outdir='{OUTDIR}',\n    filband='{PREFIX_BASE}.bands.dat'\n/")







#/      \____/      \____/      \____/      \____/      \____/      \____/      \____/
#\      /    \      /    \      /    \      /    \      /    \      /    \      /    \
# \____/      \____/      \____/      \____/      \____/      \____/      \____/      \_
# /    \      /    \      /    \      /    \      /    \      /    \      /    \      /
#/      \____/      \____/      \____/      \____/      \____/      \____/      \____/