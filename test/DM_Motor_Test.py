from DM_CAN import *
import serial
from motor_config import MOTORS_CONFIG, SERIAL_PORT, SERIAL_BAUDRATE, SERIAL_TIMEOUT

def init_motors():
    """初始化电机"""
    motors = [Motor(*config) for config in MOTORS_CONFIG]
    serial_device = serial.Serial(SERIAL_PORT, SERIAL_BAUDRATE, timeout=SERIAL_TIMEOUT)
    controller = MotorControl(serial_device)
    
    for motor in motors:
        controller.addMotor(motor)
        controller.disable(motor)
    
    return motors, controller, serial_device

def test_motor(_controller, _motor):
    """测试单个电机参数"""
    print("Motor ID:", _motor.SlaveID)
    print("Master ID:", _motor.MasterID)
    print("sub_ver:", _controller.read_motor_param(_motor, DM_variable.sub_ver))
    print("Gr:", _controller.read_motor_param(_motor, DM_variable.Gr))
    
    # switch control mode
    if _controller.switchControlMode(_motor, Control_Type.MIT):
        print("switch MIT success")
    else:
        print("switch MIT fail!!!")
    
    print("PMAX:", _controller.read_motor_param(_motor, DM_variable.PMAX))
    print("MST_ID:", _controller.read_motor_param(_motor, DM_variable.MST_ID))
    print("VMAX:", _controller.read_motor_param(_motor, DM_variable.VMAX))
    print("TMAX:", _controller.read_motor_param(_motor, DM_variable.TMAX))
    print("-" * 30)

def get_motor_status(_controller, _motor):
    """获取电机状态"""
    _controller.refresh_motor_status(_motor)
    return _motor.getPosition(), _motor.getVelocity(), _motor.getTorque(), _motor.getTemperature()

# 如果直接运行此文件，执行简单测试
if __name__ == "__main__":
    motors, controller, serial_device = init_motors()
    
    try:
        for motor in motors:
            test_motor(controller, motor)
            controller.enable(motor)
        
        for motor in motors:
            res = get_motor_status(controller, motor)
            print("Motor ID:", motor.SlaveID, "POS:", res[0], "VEL:", res[1], "TORQUE:", res[2])
    
    finally:
        # 语句结束关闭串口
        for motor in motors:
            controller.disable(motor)
        serial_device.close()