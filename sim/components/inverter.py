"""
Inverter — DC-Bus + PID-Drehzahlregler

Schnittstelle
-------------
Eingang : omega_soll [rad/s], omega_ist [rad/s], P_elec [W]
Ausgang : i_q [A]  (Strombefehl an Motor)
Zustand : V_dc [V] (DC-Bus-Spannung)

DC-Bus-Modell
-------------
C_dc · dV_dc/dt = I_supply − I_load
I_supply = P_supply / V_dc  wenn V_dc < V_dc_nom, sonst 0  (nur Laden, keine Rückspeisung)
I_load   = P_elec / V_dc                (Motorleistung aus Bus gezogen; <0 bei Rekuperation)
Rekuperation: I_load < 0 → V_dc steigt; Einspeisung stoppt bei V_dc ≥ V_dc_nom.

PID-Regler
----------
e        = omega_soll − omega_ist
i_q_raw  = Kp·e + Ki·∫e dt + Kd·de/dt
i_q      = clamp(i_q_raw, −I_max, +I_max)
Anti-Windup: Integral wird nur aktualisiert wenn Ausgang nicht sättigt.
"""


class Inverter:

    def __init__(
        self,
        V_dc_nom:  float,
        C_dc:      float,
        P_supply:  float,
        Kp:        float,
        Ki:        float,
        Kd:        float,
        I_max:     float,
    ):
        self.V_dc_nom = V_dc_nom
        self.C_dc     = C_dc
        self.P_supply = P_supply
        self.Kp       = Kp
        self.Ki       = Ki
        self.Kd       = Kd
        self.I_max    = I_max

        # Zustand
        self.V_dc      = V_dc_nom
        self._integral = 0.0
        self._e_prev   = 0.0

    def reset(self, V_dc: float = None):
        """Regler und Bus auf Anfangszustand zurücksetzen."""
        self.V_dc      = V_dc if V_dc is not None else self.V_dc_nom
        self._integral = 0.0
        self._e_prev   = 0.0

    def step(
        self,
        omega_soll: float,
        omega_ist:  float,
        P_elec:     float,
        dt:         float,
    ) -> float:
        """
        Einen Zeitschritt berechnen.
        Gibt i_q-Befehl [A] zurück; aktualisiert V_dc intern.
        """
        # --- PID Drehzahlregler ---
        e      = omega_soll - omega_ist
        de     = (e - self._e_prev) / dt if dt > 0 else 0.0
        self._e_prev = e

        i_q_raw = self.Kp * e + self.Ki * self._integral + self.Kd * de
        i_q     = max(-self.I_max, min(self.I_max, i_q_raw))

        # Anti-Windup (direktional):
        # Integral einfrieren wenn Ausgang gesättigt UND Fehler die Sättigung verstärkt.
        sat_high = i_q_raw >  self.I_max and e > 0
        sat_low  = i_q_raw < -self.I_max and e < 0
        if not (sat_high or sat_low):
            self._integral += e * dt

        # --- DC-Bus-Dynamik ---
        I_load   = P_elec / max(self.V_dc, 1.0)
        # Laden nur wenn V_dc < V_dc_nom; keine Rückspeisung ins Netz
        I_supply = (self.P_supply / max(self.V_dc, 1.0)
                    if self.V_dc < self.V_dc_nom else 0.0)
        self.V_dc += (I_supply - I_load) / self.C_dc * dt

        return i_q
