"""
DriveUnit — Gesamtsystem Motor + 2× Pumpe + Zylinder

Zustandsvektor (5 Zustände)
----------------------------
omega  : Wellendrehzahl [rad/s]
x      : Kolbenposition [m]
v      : Kolbengeschwindigkeit [m/s]   ← Kraftbilanz, nicht kinematisch
p_A    : Druck Kavität A [Pa]
p_B    : Druck Kavität B [Pa]

Gleichungen
-----------
dω/dt  = (T_motor + T_A_contrib + T_B_contrib) / J_rotating
dx/dt  = v
dv/dt  = (p_A·A_k − p_B·A_s) / m_masse
dp_A/dt = β/V_A · (Q_pump_A − A_k·v)
dp_B/dt = β/V_B · (Q_pump_B + A_s·v)

Pumpen-Betriebsmodi (ω > 0 als Referenz)
-----------------------------------------
Pumpe A (gleichsinnig montiert):
  ω > 0 → Pumpbetrieb,  fördert in A:  T_A_contrib = −(D_A·Δp_A + T_loss_A)
  ω < 0 → Motorbetrieb, saugt aus A:   T_A_contrib = −(D_A·Δp_A − T_loss_A)

Pumpe B (gegensinnig montiert):
  ω > 0 → Motorbetrieb, saugt aus B:   T_B_contrib = +(D_B·Δp_B − T_loss_B)
  ω < 0 → Pumpbetrieb,  fördert in B:  T_B_contrib = +(D_B·Δp_B + T_loss_B)

Rekuperation: T_B_contrib > 0 bei ω > 0 → entlastet Welle (Motordrehmoment sinkt).
J_rotating enthält nur rotierende Massen — kein J_eff der linearen Masse.
"""

from .components.motor import SyncMotor
from .components.pump import InternalGearUnit
from .components.cylinder import HydraulicCylinder


class DriveUnit:

    def __init__(
        self,
        motor:    SyncMotor,
        pump_A:   InternalGearUnit,
        pump_B:   InternalGearUnit,
        cylinder: HydraulicCylinder,
    ):
        self.motor    = motor
        self.pump_A   = pump_A
        self.pump_B   = pump_B
        self.cylinder = cylinder

        # Nur rotierende Massen — lineare Masse geht in Kraftbilanz ein
        self.J_rotating = motor.J + pump_A.J + pump_B.J

    def derivatives(self, state: dict, i_q: float) -> dict:
        omega = state['omega']
        x     = state['x']
        v     = state['v']
        p_A   = state['p_A']
        p_B   = state['p_B']

        cyl        = self.cylinder
        sign_omega = 1 if omega >= 0 else -1

        # --- Motor ---
        mot     = self.motor.torque(i_q, omega)
        T_motor = mot['T_shaft']

        # --- Pumpe A ---
        delta_p_A = max(0.0, p_A - cyl.p_min)
        if sign_omega >= 0:
            # Pumpbetrieb: fördert in A, Last auf Welle
            res_A       = self.pump_A.pump(abs(omega), delta_p_A)
            T_A_contrib = -res_A['T_shaft']
            Q_pump_A    = res_A['Q_out']
        else:
            # Motorbetrieb: A-Druck treibt Welle (saugt aus A)
            res_A       = self.pump_A.motor(abs(omega), delta_p_A)
            T_A_contrib = -res_A['T_shaft']   # assists negative rotation
            Q_pump_A    = -res_A['Q_in']

        # --- Pumpe B (gegensinnig montiert) ---
        delta_p_B = max(0.0, p_B - cyl.p_min)
        if sign_omega >= 0:
            # Motorbetrieb: B-Druck treibt Welle (saugt aus B), entlastet Welle
            res_B       = self.pump_B.motor(abs(omega), delta_p_B)
            T_B_contrib = +res_B['T_shaft']
            Q_pump_B    = -res_B['Q_in']
        else:
            # Pumpbetrieb: fördert in B, bremst negative Drehrichtung
            res_B       = self.pump_B.pump(abs(omega), delta_p_B)
            T_B_contrib = +res_B['T_shaft']
            Q_pump_B    = res_B['Q_out']

        # --- Wellendynamik ---
        domega = (T_motor + T_A_contrib + T_B_contrib) / self.J_rotating

        # --- Kraftbilanz Kolben (horizontal, keine externe Last) ---
        F_net = p_A * cyl.A_k - p_B * cyl.A_s
        dv    = F_net / cyl.m_masse

        # --- Druckdynamik (mit tatsächlicher Kolbengeschwindigkeit v) ---
        dp_A = cyl.dp_A_dt(x, Q_pump_A, v)
        dp_B = cyl.dp_B_dt(x, Q_pump_B, v)

        # Druckbegrenzungsventil
        if p_A >= cyl.p_max and dp_A > 0: dp_A = 0.0
        if p_B >= cyl.p_max and dp_B > 0: dp_B = 0.0
        if p_A <= cyl.p_min and dp_A < 0: dp_A = 0.0
        if p_B <= cyl.p_min and dp_B < 0: dp_B = 0.0

        return dict(
            domega=domega, dx=v, dv=dv, dp_A=dp_A, dp_B=dp_B,
            T_motor=T_motor,
            T_pump_A=abs(T_A_contrib),
            T_pump_B=abs(T_B_contrib),
            Q_A=Q_pump_A, eta_motor=mot['eta'],
            eta_pump_A=res_A.get('eta_ges', 0.0),
            P_elec=mot['P_elec'],
        )

    def step(self, state: dict, i_q: float, dt: float) -> tuple:
        """Expliziter Euler-Schritt. Gibt (new_state, deriv) zurück."""
        d = self.derivatives(state, i_q)

        new_state = {
            'omega': state['omega'] + d['domega'] * dt,
            'x':     state['x']     + d['dx']     * dt,
            'v':     state['v']     + d['dv']     * dt,
            'p_A':   state['p_A']   + d['dp_A']   * dt,
            'p_B':   state['p_B']   + d['dp_B']   * dt,
        }

        cyl = self.cylinder
        new_state['p_A'] = cyl.clamp_pressure(new_state['p_A'])
        new_state['p_B'] = cyl.clamp_pressure(new_state['p_B'])
        new_state['x']   = cyl.clamp_position(new_state['x'])

        # Endlage: v stoppen wenn Anschlag erreicht
        if new_state['x'] <= 0.0 and new_state['v'] < 0:
            new_state['v'] = 0.0
        if new_state['x'] >= cyl.L_max and new_state['v'] > 0:
            new_state['v'] = 0.0

        return new_state, d
