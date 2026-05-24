from sim.runner import run_simulation


def print_summary(log):
    print(f"{'t[s]':>6}  {'omega[r/s]':>10}  {'x[mm]':>7}  {'p_A[bar]':>9}  {'p_B[bar]':>9}  {'T_mot[Nm]':>10}  {'Q_A[l/min]':>10}")
    print("-" * 80)
    step = max(1, len(log) // 20)
    for r in log[::step]:
        print(f"{r['t']:6.2f}  {r['omega']:9.1f}  {r['x']:7.1f}  {r['p_A']:9.2f}  {r['p_B']:9.2f}  {r['T_mot']:10.2f}  {r['Q_A']:10.2f}")


if __name__ == "__main__":
    print("Simulation läuft...")
    log = run_simulation()
    print_summary(log)
    print(f"\nEndposition: {log[-1]['x']:.1f} mm  (max: 500 mm)")
    print(f"Maximaldrehzahl: {max(r['omega'] for r in log):.1f} rad/s")
    print(f"Maximaldruck A:  {max(r['p_A']   for r in log):.1f} bar")
