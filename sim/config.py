"""
Systemparameter — hier alle Werte pflegen.

Einheiten immer in SI (m, Pa, N, kg, rad/s).
Kommentare dürfen bar, mm, ccm, rpm verwenden zur Lesbarkeit.
"""

import math

# ==============================================================================
# MOTOR — Permanentmagnet-Synchronmaschine (PMSM)
# Leistungsbereich: 5–50 kW, typisch 3000 rpm
# ==============================================================================
MOTOR = dict(

    Kt = 3.0,
    # [N·m/A] Drehmomentkonstante.
    # Bestimmt wie viel Drehmoment pro Ampere erzeugt wird: T = Kt · i_q.
    # Schätzung: Kt = T_nenn / I_nenn  (aus Datenblatt).
    # Typisch 0.5–3 N·m/A für Motoren in diesem Leistungsbereich.

    R = 0.5,
    # [Ohm] Wicklungswiderstand (Strangwiderstand einer Phase).
    # Verursacht ohmsche Verluste: P_Cu = R · i_q².
    # Direkt messbar mit Ohmmeter zwischen zwei Motorklemmen (dann /2 für Strang).
    # Typisch 0.1–2 Ohm je nach Motorgröße.

    c_iron = 0.3,
    # [N·m] Eisenverlustkonstante — konstantes Bremsmoment durch Wirbelströme
    # und Ummagnetisierungsverluste im Stator.
    # Wirkt unabhängig von Last, nur drehzahlabhängig (hier vereinfacht konstant).
    # Bestimmung: Leerlaufversuch — Motor dreht ohne Last, c_iron ≈ T_gemessen.
    # Typisch 1–5% des Nennmomentes.

    J_motor = 0.01,
    # [kg·m²] Massenträgheitsmoment des Rotors.
    # Bestimmt wie schnell der Motor auf Momentänderungen reagiert: dω/dt = T/J.
    # Aus Datenblatt. Typisch 0.001–0.1 kg·m² für diese Leistungsklasse.
)

MOTOR_SYS = dict(

    omega_nom = 3000 * 2 * math.pi / 60,
    # [rad/s] Nenndrehzahl des Motors (hier 1500 rpm → ~157 rad/s).
    # Wird zur Auslegung der Pumpenverdrängung verwendet (D = A·v/omega_nom).
    # Nicht direkt im Motormodell, sondern Systemauslegungsparameter.

    I_max = 50.0,
    # [A] Maximal zulässiger Strom — Hardwaregrenze des Umrichters.
    # Begrenzt das maximale Drehmoment: T_max = Kt · I_max.
    # Später vom Umrichtermodell als Clamp verwendet.
)

# ==============================================================================
# INVERTER — Umrichter mit DC-Bus
# ==============================================================================
INVERTER = dict(

    V_dc_nom = 560.0,
    # [V] Nenn-Zwischenkreisspannung (typisch 400 V AC × √2 = 565 V, hier 560 V).

    C_dc = 0.001,
    # [F] Zwischenkreiskondensator (hier 1000 µF).
    # Puffert Leistungsschwankungen; kleine C → starke Spannungseinbrüche.

    P_supply = 10000.0,
    # [W] Einspeiseleistung der Versorgung (Gleichrichter + Netzanschluss).
    # Modelliert als Konstantleistungsquelle: I_supply = P_supply / V_dc.
    # Keine Rückspeisung ins Netz — bei Rekuperation steigt V_dc.
    # Bei 10 kW / 560 V → I_supply ≈ 17.9 A im Nennbetrieb.
)

# ==============================================================================
# SPEED_CTRL — PID-Drehzahlregler im Umrichter
# Eingang: Solldrehzahl [rad/s]   Ausgang: i_q-Befehl [A]
# ==============================================================================
SPEED_CTRL = dict(

    Kp = 0.5,
    # [A/(rad/s)] Proportionalanteil.
    # Bei omega_err = 104.7 rad/s (1000 rpm) → i_q = 52 A → sofort Vollstrom.
    # Höherer Wert → schnellere Reaktion, aber Überschwingen.

    Ki = 8.0,
    # [A/rad] Integralanteil — eliminiert stationären Fehler.
    # Deutlich erhöht für schnelles Einregeln gegen Pumpenlast.

    Kd = 0.005,
    # [A·s/rad] Differentialanteil — dämpft Überschwingen bei Sollwertsprüngen.
    # Vorsicht: verstärkt Messrauschen. Bei glattem ω-Signal klein halten.
)

# ==============================================================================
# ZYLINDER — doppeltwirkender Hydraulikzylinder
# Seite A = Kolbenseite (große Fläche, Ausfahren)
# Seite B = Stangenseite (kleine Ringfläche, Einfahren)
# ==============================================================================
CYLINDER = dict(

    d_kolben = 0.070,
    # [m] Kolbendurchmesser (hier 70 mm).
    # Bestimmt die Kolbenfläche A_k = π/4 · d².
    # Größere Fläche → mehr Kraft bei gleichem Druck, aber mehr Volumenstrom nötig.

    d_stange = 0.050,
    # [m] Stangendurchmesser (hier 50 mm).
    # Die Ringfläche ergibt sich aus A_s = π/4 · (d_kolben² − d_stange²).
    # Bestimmt das Flächenverhältnis A_k/A_s → Kraftasymmetrie zwischen
    # Ausfahren und Einfahren, und das Verdrängungsverhältnis Pumpe A / Pumpe B.

    L_max = 0.500,
    # [m] Maximaler Kolbenhub (hier 500 mm).
    # Begrenzt die Kolbenposition: 0 ≤ x ≤ L_max.
    # Bei x=0 und x=L_max wird mechanischer Anschlag simuliert.

    m_masse = 100.0,
    # [kg] Bewegte horizontale Masse (Kolben + Stange + angehängte Last).
    # Wird in effektives Trägheitsmoment auf der Welle umgerechnet:
    # J_eff = m · (D_A / A_k)²
    # Vertikal bewegte Lasten (Gewichtskraft) werden separat im Lastkollektiv erfasst.

    # --- Hydraulikleitungen ---

    d_rohr_A = 0.010,
    # [m] Innendurchmesser der Leitung zwischen Pumpe A und Kavität A (hier 10 mm).
    # Bestimmt das Leitungsvolumen: V_rohr = π/4 · d² · L.
    # Leitungsvolumen erhöht die hydraulische Kapazität → langsamerer Druckaufbau.

    L_rohr_A = 0.500,
    # [m] Länge der Leitung Pumpe A → Kavität A (hier 500 mm).

    d_rohr_B = 0.010,
    # [m] Innendurchmesser der Leitung zwischen Pumpe B und Kavität B (hier 10 mm).

    L_rohr_B = 1.000,
    # [m] Länge der Leitung Pumpe B → Kavität B (hier 1000 mm).
    # Länger als A weil Pumpe B auf der anderen Seite sitzt.

    # --- Hydraulische Randbedingungen ---

    beta = 1e9,
    # [Pa] Kompressionsmodul des Öls (Bulk modulus).
    # Beschreibt die Steifigkeit des Öls: dp = β · dV/V.
    # Hier vereinfacht linear mit 1% Volumenänderung pro 100 bar → β = 1e9 Pa.
    # In Wirklichkeit druckabhängig (bei Niederdrücken weicher wegen gelöster Luft),
    # für entgastes Mineralöl und p > 20 bar ist die Linearisierung ausreichend.

    p_min = 4e5,
    # [Pa] Druckboden des Systems (hier 4 bar).
    # Setzt sich zusammen aus: Tankdruck 3 bar + Öffnungsdruck Rückschlagventil 1 bar.
    # Der Druck in keiner Kavität kann unter diesen Wert fallen —
    # bei Unterschreitung öffnet das Rückschlagventil und Tank speist nach.

    p_max = 300e5,
    # [Pa] Maximaldruck, begrenzt durch Druckbegrenzungsventil (hier 300 bar).
    # Gilt für beide Kavitäten A und B.
    # Bei Überschreitung öffnet das DBV und Öl fließt drucklos in den Tank.
)

# ==============================================================================
# PUMPEN — Innenzahnradpumpen (InternalGearUnit)
# Pumpe A treibt Kavität A (Kolbenseite), dreht mit +omega
# Pumpe B treibt Kavität B (Stangenseite), dreht mit −omega (gegensinnig)
# D_A/D_B = 40/20 = 2.0 ≈ A_k/A_s = 2.04 → kinematischer Abgleich (2% Mismatch)
# ==============================================================================
PUMP_A = dict(

    D = 40e-6 / (2 * math.pi),
    # [m³/rad] 40 ccm — Kolbenseite. Pro Radian Wellendrehung gefördertes Volumen.

    p_ref = 300e5,
    # [Pa] Referenzdruck für die Verlustparametrierung (hier = p_max = 300 bar).
    # Alle alpha-Werte beziehen sich auf diesen Druck.
    # T_ref = D · p_ref ist das ideale Nennmoment bei Referenzdruck.

    alpha_base = 0.05,
    # [-] Grundreibungsanteil — konstantes Verlustmoment als Bruchteil von T_ref.
    # Entsteht durch Lagerreibung und Dichtungen, unabhängig von Druck und Drehzahl.
    # T_loss_base = alpha_base · T_ref
    # Schätzung: aus mechanischem Gesamtwirkungsgrad bei Nennpunkt.
    # Hier: 5% → die Pumpe braucht 5% des Nennmomentes allein zum Drehen.

    alpha_pres = 0.05,
    # [-] Druckabhängiger Reibungsanteil — steigt linear von 0 bis alpha_pres·T_ref.
    # Entsteht durch hydrostatische Kompensation: Druck presst Zahnräder gegen
    # Gehäuse und Seitenplatten (bei doppelt kompensierter Bauweise).
    # T_loss_pres = alpha_pres · T_ref · (Δp / p_ref)
    # Hier: 5% bei p_ref → zusammen mit alpha_base 10% Gesamtverlust bei 300 bar.

    alpha_vol = 0.05,
    # [-] Volumetrischer Verlustanteil (Leckage) — steigt linear mit Δp.
    # Öl fließt über Spalte zwischen Zahnrädern und Gehäuse zurück zur Saugseite.
    # Q_leck = alpha_vol · Q_ideal · (Δp / p_ref)
    # Hier: 5% bei p_ref → volumetrischer Wirkungsgrad 95% bei 300 bar.
    # Bei Δp = 0 ist die Leckage null → η_vol = 100%.

    J_pump = 0.002,
    # [kg·m²] Massenträgheit des Pumpenrotors (Innen- und Außenzahnrad).
    # Addiert sich zur Motorträgheit im Gesamtsystem: J_total = J_motor + J_A + J_B + J_eff.
    # Typisch 10–20% der Motorträgheit.
)

PUMP_B = dict(

    D = 20e-6 / (2 * math.pi),
    # [m³/rad] 20 ccm — Stangenseite. Kleiner als Pumpe A wegen A_s < A_k.

    p_ref      = 300e5,   # [Pa]  siehe PUMP_A

    alpha_base = 0.05,    # [-]   siehe PUMP_A

    alpha_pres = 0.05,    # [-]   siehe PUMP_A

    alpha_vol  = 0.05,    # [-]   siehe PUMP_A

    J_pump = 0.001,
    # [kg·m²] Massenträgheit Pumpe B — kleiner als Pumpe A,
    # weil Pumpe B wegen der kleineren Stangenfläche auch kleiner baut.
)

# ==============================================================================
# SIMULATION
# ==============================================================================
SIM = dict(

    dt = 1e-4,
    # [s] Zeitschrittweite des Euler-Integrators (hier 100 µs).
    # Muss klein genug sein für die steifste Dynamik im System.
    # Faustregel: dt < 1/(10 · f_max), wobei f_max die höchste Eigenfrequenz ist.
    # Die hydraulische Steifigkeit β/V kann sehr hohe Frequenzen erzeugen —
    # bei kleinem Volumen (Endlage) ggf. dt auf 10 µs reduzieren.

    t_end = 10.0,
    # [s] Gesamtdauer der Simulation.

    log_every = 50,
    # [-] Nur jeden n-ten Zeitschritt speichern.
    # Bei dt=100µs und log_every=50 → Ausgabe alle 5 ms → 200 Punkte/s.
    # Verhindert übermäßigen Speicherverbrauch bei langen Simulationen.

    # --- Anfangszustand ---

    x0 = 0.0,
    # [m] Startposition des Kolbens (hier vollständig eingefahren).

    omega0 = 0.0,
    # [rad/s] Startdrehzahl der Welle (Stillstand).

    p_A0 = 4e5,
    # [Pa] Anfangsdruck Kavität A = p_min (System im Ruhezustand unter Tankdruck).

    p_B0 = 4e5,
    # [Pa] Anfangsdruck Kavität B = p_min.

    # --- Teststimulus ---

    t_start_iq = 0.5,
    # [s] Zeitpunkt des i_q-Sprunges. Vor diesem Zeitpunkt läuft das System im
    # Leerlauf (i_q = 0), danach wird i_q_test angelegt.

    i_q_test = 10.0,
    # [A] Stromsprung für den Testlauf.
    # Erzeugt ein Drehmoment von T = Kt · i_q_test.
    # Sollte deutlich unter I_max liegen.
)
