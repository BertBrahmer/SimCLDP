"""
HydraulicCylinder — doppeltwirkender Hydraulikzylinder

Konvention
----------
Seite A : Kolbenseite  (Fläche A_k)
Seite B : Stangenseite (Fläche A_s = A_k - A_stange)

Positive Bewegung: Kolben fährt aus (x steigt)
  → Pumpe A fördert in Kavität A
  → Pumpe B saugt aus Kavität B

Parameter
---------
d_kolben   : Kolbendurchmesser [m]
d_stange   : Stangendurchmesser [m]
L_max      : maximaler Hub [m]
m_masse    : bewegte horizontale Masse [kg]
d_rohr_A   : Rohrdurchmesser Leitung A [m]
L_rohr_A   : Rohrlänge Leitung A [m]
d_rohr_B   : Rohrdurchmesser Leitung B [m]
L_rohr_B   : Rohrlänge Leitung B [m]
beta       : Kompressionsmodul Öl [Pa]     default 1e9 Pa (1% / 100 bar)
p_min      : Druckboden [Pa]               default 4 bar (Tank 3 bar + RV 1 bar)
p_max      : Druckbegrenzung [Pa]          default 300 bar
"""

import math


class HydraulicCylinder:

    def __init__(
        self,
        d_kolben: float,
        d_stange: float,
        L_max: float,
        m_masse: float,
        d_rohr_A: float,
        L_rohr_A: float,
        d_rohr_B: float,
        L_rohr_B: float,
        beta: float  = 1e9,
        p_min: float = 4e5,
        p_max: float = 300e5,
    ):
        # Flächen
        self.A_k = math.pi / 4 * d_kolben ** 2
        self.A_s = math.pi / 4 * (d_kolben ** 2 - d_stange ** 2)

        self.L_max   = L_max
        self.m_masse = m_masse
        self.beta    = beta
        self.p_min   = p_min
        self.p_max   = p_max

        # Leitungsvolumina
        self.V_rohr_A = math.pi / 4 * d_rohr_A ** 2 * L_rohr_A
        self.V_rohr_B = math.pi / 4 * d_rohr_B ** 2 * L_rohr_B

        # Effektives Trägheitsmoment der linearen Masse
        # J_eff = m · (dx/dφ)² = m · (D_k / A_k)² — wird von DriveUnit gesetzt
        # hier nur m speichern, D_k kommt von der Pumpe
        self.J_eff = None   # wird in DriveUnit berechnet

    def V_A(self, x: float) -> float:
        """Gesamtvolumen Seite A bei Kolbenposition x [m³]."""
        return self.A_k * x + self.V_rohr_A

    def V_B(self, x: float) -> float:
        """Gesamtvolumen Seite B bei Kolbenposition x [m³]."""
        return self.A_s * (self.L_max - x) + self.V_rohr_B

    def clamp_pressure(self, p: float) -> float:
        """Druckbegrenzung: p_min ≤ p ≤ p_max."""
        return max(self.p_min, min(self.p_max, p))

    def clamp_position(self, x: float) -> float:
        """Positionsbegrenzung: 0 ≤ x ≤ L_max."""
        return max(0.0, min(self.L_max, x))

    def at_endstop(self, x: float) -> tuple:
        """Gibt zurück ob Kolben an Endlage (links, rechts)."""
        return (x <= 0.0, x >= self.L_max)

    def dp_A_dt(self, x: float, Q_pump_A: float, v_kolben: float) -> float:
        """Druckänderung Seite A [Pa/s]."""
        dQ = Q_pump_A - self.A_k * v_kolben
        return self.beta / self.V_A(x) * dQ

    def dp_B_dt(self, x: float, Q_pump_B: float, v_kolben: float) -> float:
        """Druckänderung Seite B [Pa/s]."""
        dQ = Q_pump_B + self.A_s * v_kolben
        return self.beta / self.V_B(x) * dQ

    def force_net(self, p_A: float, p_B: float) -> float:
        """Nettokraft auf Kolben [N], positiv = ausfahren."""
        return p_A * self.A_k - p_B * self.A_s
