from .config import SIM
from .factory import build_system, build_inverter

_DEFAULT_STATE = lambda: {
    'omega': SIM['omega0'],
    'x':     SIM['x0'],
    'v':     0.0,
    'p_A':   SIM['p_A0'],
    'p_B':   SIM['p_B0'],
}


def run_simulation(
    duration: float   = None,
    dt: float         = None,
    i_q_value: float  = None,
    state0: dict      = None,
    t_start_iq: float = None,
) -> list:
    duration    = duration    if duration    is not None else SIM['t_end']
    dt          = dt          if dt          is not None else SIM['dt']
    i_q_value   = i_q_value   if i_q_value   is not None else SIM['i_q_test']
    t_start_iq  = t_start_iq  if t_start_iq  is not None else SIM['t_start_iq']

    system = build_system()
    state  = dict(_DEFAULT_STATE(), **(state0 or {}))

    log = []
    t = 0.0
    steps     = int(duration / dt)
    log_every = max(1, steps // 2000)

    for i in range(steps):
        i_q = i_q_value if t >= t_start_iq else 0.0
        state, deriv = system.step(state, i_q, dt)
        t += dt

        if i % log_every == 0:
            log.append({
                't':     t,
                'omega': state['omega'],
                'v':     state['v'],
                'x':     state['x'] * 1000,
                'p_A':   state['p_A'] / 1e5,
                'p_B':   state['p_B'] / 1e5,
                'T_mot': deriv['T_motor'],
                'Q_A':   deriv['Q_A'] * 1000 * 60,
            })

    return log


def _soll_from_profile(t: float, profile: list) -> float:
    """Stufenprofil: [(t0, omega0), (t1, omega1), ...] aufsteigend."""
    omega = 0.0
    for t_switch, omega_val in profile:
        if t >= t_switch:
            omega = omega_val
    return omega


def run_controlled(
    profile:  list,
    duration: float = None,
    dt:       float = None,
    state0:   dict  = None,
) -> list:
    """
    Geschlossener Regelkreis: Inverter-PID regelt nach Sollwertprofil.
    profile: [(t0, omega0_rad_s), (t1, omega1_rad_s), ...]
    """
    duration = duration if duration is not None else SIM['t_end']
    dt       = dt       if dt       is not None else SIM['dt']

    system   = build_system()
    inverter = build_inverter()
    state    = dict(_DEFAULT_STATE(), **(state0 or {}))
    inverter.reset()

    log = []
    t = 0.0
    steps     = int(duration / dt)
    log_every = max(1, steps // 2000)
    P_elec    = 0.0

    for i in range(steps):
        soll = _soll_from_profile(t, profile)
        i_q  = inverter.step(soll, state['omega'], P_elec, dt)

        state, deriv = system.step(state, i_q, dt)
        P_elec = deriv['P_elec']
        t += dt

        if i % log_every == 0:
            log.append({
                't':          t,
                'omega':      state['omega'],
                'omega_soll': soll,
                'v':          state['v'],
                'x':          state['x'] * 1000,
                'p_A':        state['p_A'] / 1e5,
                'p_B':        state['p_B'] / 1e5,
                'i_q':        i_q,
                'V_dc':       inverter.V_dc,
                'T_mot':      deriv['T_motor'],
                'Q_A':        deriv['Q_A'] * 1000 * 60,
                'P_elec':     deriv['P_elec'] / 1000,  # kW
            })

    return log
