"""
Mehrstufiges Drehzahlprofil — geschlossener Regelkreis (Inverter PID)
  t=0.1 s  →  +1000 rpm
  t=0.3 s  →     0 rpm
  t=0.4 s  →  -1000 rpm
Startposition: x0 = 10 mm, System ausgeglichen
"""

import math
import matplotlib.pyplot as plt
from sim.runner import run_controlled
from sim.config import CYLINDER, INVERTER

RPM_TO_RADS = 2 * math.pi / 60

PROFILE = [
    (0.1,  1000 * RPM_TO_RADS),
    (0.3,  0.0),
    (0.4, -1000 * RPM_TO_RADS),
]

log = run_controlled(
    profile  = PROFILE,
    duration = 1.0,
    state0   = {
        'omega': 0.0,
        'x':     0.010,
        'p_A':   4e5,
        'p_B':   4e5,
    },
)

t        = [r['t']                          for r in log]
rpm      = [r['omega'] * 60 / (2*math.pi)  for r in log]
rpm_soll = [r['omega_soll'] * 60 / (2*math.pi) for r in log]
x        = [r['x']                          for r in log]
p_A      = [r['p_A']                        for r in log]
p_B      = [r['p_B']                        for r in log]
V_dc     = [r['V_dc']                       for r in log]
i_q      = [r['i_q']                        for r in log]
P_elec   = [r['P_elec']                     for r in log]

L_max_mm = CYLINDER['L_max'] * 1000
V_dc_nom = INVERTER['V_dc_nom']

fig, axes = plt.subplots(5, 1, figsize=(10, 13), sharex=True)
fig.suptitle('Drehzahlprofil: +1000 / 0 / -1000 rpm — Startpos. 10 mm', fontsize=11)

# Sprungzeitpunkte einzeichnen
for t_sw, _ in PROFILE:
    for ax in axes:
        ax.axvline(t_sw, color='gray', linestyle=':', linewidth=0.8)

# --- Drehzahl ---
axes[0].plot(t, rpm_soll, color='steelblue', linestyle='--', linewidth=1.0, label='soll')
axes[0].plot(t, rpm,      color='steelblue', linewidth=1.5,                 label='ist')
axes[0].set_ylabel('Drehzahl [rpm]')
axes[0].legend(loc='upper right', fontsize=8)
axes[0].grid(True, alpha=0.4)

# --- Drücke ---
axes[1].plot(t, p_A, color='tomato',  label='p_A Kolbenseite')
axes[1].plot(t, p_B, color='orange',  label='p_B Stangenseite')
axes[1].set_ylabel('Druck [bar]')
axes[1].legend(loc='upper right', fontsize=8)
axes[1].grid(True, alpha=0.4)

# --- Position ---
axes[2].plot(t, x, color='seagreen')
axes[2].axhline(L_max_mm, color='red', linestyle=':', linewidth=0.8, label=f'Endlage {L_max_mm:.0f} mm')
axes[2].set_ylabel('Position [mm]')
axes[2].legend(loc='upper right', fontsize=8)
axes[2].grid(True, alpha=0.4)

# --- DC-Bus ---
axes[3].plot(t, V_dc, color='mediumpurple')
axes[3].axhline(V_dc_nom, color='gray', linestyle=':', linewidth=0.8, label=f'Nenn {V_dc_nom:.0f} V')
axes[3].set_ylabel('V_dc [V]')
axes[3].legend(loc='upper right', fontsize=8)
axes[3].grid(True, alpha=0.4)

# --- Strom & elektr. Leistung ---
ax4b = axes[4].twinx()
axes[4].plot(t, i_q,    color='crimson',      linewidth=1.2, label='i_q [A]')
ax4b.plot(   t, P_elec, color='darkorange',   linewidth=1.0, linestyle='--', label='P_elec [kW]')
ax4b.axhline(0, color='gray', linestyle=':', linewidth=0.8)
axes[4].set_ylabel('i_q [A]', color='crimson')
ax4b.set_ylabel('P_elec [kW]', color='darkorange')
axes[4].set_xlabel('Zeit [s]')
lines1, labels1 = axes[4].get_legend_handles_labels()
lines2, labels2 = ax4b.get_legend_handles_labels()
axes[4].legend(lines1 + lines2, labels1 + labels2, loc='upper right', fontsize=8)
axes[4].grid(True, alpha=0.4)

plt.tight_layout()
plt.show()
