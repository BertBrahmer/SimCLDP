"""
SyncMotor — vereinfachtes PMSM-Modell
i_d = 0 (unterhalb Feldschwächung, bis ~150% Nenndrehzahl)

Parameter
---------
Kt      : Drehmomentkonstante [N·m/A]         → aus Datenblatt: T_nom / I_nom
R       : Wicklungswiderstand [Ohm]            → messbar mit Ohmmeter
c_iron  : Eisenverlustkonstante [N·m]          → Leerlaufversuch bei Nenndrehzahl
J_motor : Massenträgheit Rotor [kg·m²]         → aus Datenblatt
"""


class SyncMotor:

    def __init__(
        self,
        Kt: float,
        R: float,
        c_iron: float,
        J_motor: float,
    ):
        self.Kt      = Kt
        self.R       = R
        self.c_iron  = c_iron
        self.J       = J_motor

    def torque(self, i_q: float, omega: float) -> dict:
        """
        Netto-Wellenmoment (stromgeregelter PMSM, unterhalb Feldschwächung).
        Kupferverluste sind elektrische Wärmeverluste — kein mechanisches Bremsmoment.
        T_shaft = Kt·i_q − sign·T_fe
        """
        T_em    = self.Kt * i_q
        T_fe    = self.c_iron
        T_cu    = self.R * i_q ** 2          # [W] elektrische Verlustleistung
        sign    = 1.0 if omega >= 0 else -1.0
        T_shaft = T_em - sign * T_fe

        # Elektrische Eingangsleistung: P = U·i = (Kt·ω)·i_q + R·i_q²
        P_elec  = self.Kt * omega * i_q + T_cu   # [W], negativ = Rekuperation
        P_mech  = T_shaft * omega
        eta     = abs(P_mech) / abs(P_elec) if abs(P_elec) > 0 else 0.0

        return dict(
            T_em=T_em,
            T_loss_copper=T_cu,
            T_loss_iron=T_fe,
            T_shaft=T_shaft,
            P_elec=P_elec,
            eta=eta,
        )
