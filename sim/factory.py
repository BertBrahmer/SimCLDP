from .config import MOTOR, CYLINDER, PUMP_A, PUMP_B, INVERTER, SPEED_CTRL, MOTOR_SYS
from .components.motor import SyncMotor
from .components.pump import InternalGearUnit
from .components.cylinder import HydraulicCylinder
from .components.inverter import Inverter
from .drive_unit import DriveUnit


def build_system() -> DriveUnit:
    motor  = SyncMotor(**MOTOR)
    cyl    = HydraulicCylinder(**CYLINDER)
    pump_a = InternalGearUnit(**PUMP_A)
    pump_b = InternalGearUnit(**PUMP_B)
    return DriveUnit(motor, pump_a, pump_b, cyl)


def build_inverter() -> Inverter:
    return Inverter(**INVERTER, **SPEED_CTRL, I_max=MOTOR_SYS['I_max'])
