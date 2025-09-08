import math
from DM_CAN import *
import serial
import time

MOTORS_CONFIG = [
    [DM_Motor_Type.DM10010L,0x01,0x11],
    [DM_Motor_Type.DM10010L,0x02,0x12],
    [DM_Motor_Type.DM4340_48V,0x03,0x13],
    [DM_Motor_Type.DM4340_48V,0x04,0x14],
    [DM_Motor_Type.DM4310_48V,0x05,0x15],
    [DM_Motor_Type.DM4310_48V,0x06,0x16],
    [DM_Motor_Type.DM4310_48V,0x07,0x17],
]
motors = [Motor(*config) for config in MOTORS_CONFIG]
serial_device = serial.Serial('/dev/ttyACM0', 921600, timeout=0.5)
controller=MotorControl(serial_device)
for motor in motors:
    controller.addMotor(motor)
    controller.disable(motor)

def test_motor(_controller,_motor):
    print("Motor ID:",_motor.SlaveID)
    print("Master ID:",_motor.MasterID)
    print("sub_ver:",_controller.read_motor_param(_motor,DM_variable.sub_ver))
    print("Gr:",_controller.read_motor_param(_motor,DM_variable.Gr))
    # switch control mode
    if _controller.switchControlMode(_motor,Control_Type.POS_VEL):
        print("switch POS_VEL success")
    else:
        print("switch POS_VEL fail!!!")
    print("PMAX:",_controller.read_motor_param(_motor,DM_variable.PMAX))
    print("MST_ID:",_controller.read_motor_param(_motor,DM_variable.MST_ID))
    print("VMAX:",_controller.read_motor_param(_motor,DM_variable.VMAX))
    print("TMAX:",_controller.read_motor_param(_motor,DM_variable.TMAX))
    print("------------------------------")

def get_motor_status(_controller,_motor):
    _controller.refresh_motor_status(_motor)
    return _motor.getPosition(),_motor.getVelocity(),_motor.getTorque()

for motor in motors:
    test_motor(controller,motor)
    controller.enable(motor)

for motor in motors:
    res = get_motor_status(controller,motor)
    print("Motor ID:",motor.SlaveID,"POS:",res[0],"VEL:",res[1],"TORQUE:",res[2])
#语句结束关闭串口

for motor in motors:
    controller.disable(motor)
serial_device.close()

########----------------------------
# if MotorControl1.change_motor_param(Motor1,DM_variable.KP_APR,54):
#     print("write success")


# MotorControl1.enable(Motor3)
# MotorControl1.save_motor_param(Motor1)
# MotorControl1.save_motor_param(Motor2)
# MotorControl1.enable(Motor1)
# MotorControl1.enable(Motor2)
# i=0
# while i<10000:
#     q=math.sin(time.time())
#     i=i+1
#     # MotorControl1.control_pos_force(Motor1, 10, 1000,100)
#     # MotorControl1.control_Vel(Motor1, q*5)
#     MotorControl1.control_Pos_Vel(Motor1,q*8,30)
#     # print("Motor1:","POS:",Motor1.getPosition(),"VEL:",Motor1.getVelocity(),"TORQUE:",Motor1.getTorque())
#     # MotorControl1.controlMIT(Motor2, 35, 0.1, 8*q, 0, 0)

#     MotorControl1.control_Vel(Motor2, 8*q)
#     # print("Motor2:","POS:",Motor2.getPosition(),"VEL:",Motor2.getVelocity(),"TORQUE:",Motor2.getTorque())
#     # print(Motor1.getTorque())
#     # print(Motor2.getTorque())
#     time.sleep(0.001)
#     # MotorControl1.control(Motor3, 50, 0.3, q, 0, 0)