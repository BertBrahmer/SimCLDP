"""
InternalGearUnit — doppelt kompensierte Innenzahnradpumpe / -motor

Verlustmodell
-------------
Mechanisch:
  T_loss_base     : konstante Grundreibung (Lager, Dichtungen)
  T_loss_pressure : druckabhängige Reibung (hydrostatische Kompensation)
  Beide definiert als Bruchteil von T_ref = D · p_ref

Volumetrisch:
  Q_leak          : linear mit Δp steigend
  Definiert als Bruchteil von Q_ideal bei p_ref

Parameter
---------
D           : Verdrängung [m³/rad]            z.B. 10cc → 10e-6 / (2π)
p_ref       : Referenz-/Maximaldruck [Pa]     default 300 bar
alpha_base  : Konstantreibung, Anteil T_ref   default 0.05  (5%)
alpha_pres  : Druckreibung,   Anteil T_ref    default 0.05  (5%)
alpha_vol   : Leckage, Anteil Q_ideal@p_ref   default 0.05  (5%)
J_pump      : Massenträgheit [kg·m²]
"""


class InternalGearUnit:

    def __init__(
        self,
        D: float,
        p_ref: float      = 300e5,
        alpha_base: float = 0.05,
        alpha_pres: float = 0.05,
        alpha_vol: float  = 0.05,
        J_pump: float     = 0.001,
    ):
        self.D          = D
        self.p_ref      = p_ref
        self.alpha_base = alpha_base
        self.alpha_pres = alpha_pres
        self.alpha_vol  = alpha_vol
        self.J          = J_pump

        self.T_ref = D * p_ref  # ideales Moment bei p_ref

    # ------------------------------------------------------------------
    # Verlustterme
    # ------------------------------------------------------------------

    def T_loss_base(self) -> float:
        """Konstante Grundreibung [N·m]."""
        return self.alpha_base * self.T_ref

    def T_loss_pressure(self, delta_p: float) -> float:
        """Druckabhängige Reibung [N·m]."""
        return self.alpha_pres * self.T_ref * (delta_p / self.p_ref)

    def T_loss_total(self, delta_p: float) -> float:
        return self.T_loss_base() + self.T_loss_pressure(delta_p)

    def Q_leak(self, omega: float, delta_p: float) -> float:
        """Leckagefluss [m³/s], linear in Δp."""
        Q_ideal = self.D * abs(omega)
        return self.alpha_vol * Q_ideal * (delta_p / self.p_ref)

    # ------------------------------------------------------------------
    # Betriebsmodi
    # ------------------------------------------------------------------

    def pump(self, omega: float, delta_p: float) -> dict:
        """Pumpenbetrieb: omega > 0, delta_p > 0."""
        T_ideal = self.D * delta_p
        T_loss  = self.T_loss_total(delta_p)
        T_shaft = T_ideal + T_loss          # Antriebsmoment inkl. Verluste

        Q_ideal = self.D * omega
        Q_leck  = self.Q_leak(omega, delta_p)
        Q_out   = Q_ideal - Q_leck

        eta_mech = T_ideal / T_shaft if T_shaft > 0 else 0.0
        eta_vol  = Q_out   / Q_ideal if Q_ideal > 0 else 0.0
        eta_ges  = eta_mech * eta_vol

        return dict(
            T_shaft=T_shaft, T_ideal=T_ideal, T_loss=T_loss,
            Q_out=Q_out,     Q_ideal=Q_ideal, Q_leck=Q_leck,
            eta_mech=eta_mech, eta_vol=eta_vol, eta_ges=eta_ges,
        )

    def motor(self, omega: float, delta_p: float) -> dict:
        """Motorbetrieb (Rekuperation): Druck treibt Welle an."""
        T_ideal = self.D * delta_p
        T_loss  = self.T_loss_total(delta_p)
        T_shaft = T_ideal - T_loss          # nutzbares Wellenmoment

        Q_ideal = self.D * abs(omega)
        Q_leck  = self.Q_leak(omega, delta_p)
        Q_in    = Q_ideal + Q_leck          # mehr Volumenstrom nötig

        eta_mech = T_shaft / T_ideal if T_ideal > 0 else 0.0
        eta_vol  = Q_ideal / Q_in    if Q_in    > 0 else 0.0
        eta_ges  = eta_mech * eta_vol

        return dict(
            T_shaft=T_shaft, T_ideal=T_ideal, T_loss=T_loss,
            Q_in=Q_in,       Q_ideal=Q_ideal, Q_leck=Q_leck,
            eta_mech=eta_mech, eta_vol=eta_vol, eta_ges=eta_ges,
        )
