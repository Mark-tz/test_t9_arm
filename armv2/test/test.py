from DM_Motor_Test import init_motors, test_motor, get_motor_status
from motor_monitor import MotorMonitor
from motor_config import MOTORS_CONFIG

class MotorTestSystem:
    """电机测试系统"""
    
    def __init__(self):
        self.motors, self.controller, self.serial_device = init_motors()
        self.monitor = MotorMonitor(motor_count=len(MOTORS_CONFIG))
    
    def run_initial_tests(self):
        """运行初始测试"""
        self.monitor.print_info("开始电机初始化测试...")
        
        # 测试每个电机
        for motor in self.motors:
            test_motor(self.controller, motor)
            # self.controller.enable(motor)
        
        self.monitor.print_info("电机初始化完成!", "bold green")
    
    def get_all_motors_data(self):
        """获取所有电机的实时数据 - 作为回调函数提供给监控组件"""
        positions = []
        velocities = []
        torques = []
        
        for motor in self.motors:
            pos, vel, torque = get_motor_status(self.controller, motor)
            positions.append(round(pos, 2) if pos is not None else 0.0)
            velocities.append(round(vel, 2) if vel is not None else 0.0)
            torques.append(round(torque, 2) if torque is not None else 0.0)
        
        return positions, velocities, torques
    
    def run_monitor(self):
        """运行实时监控"""
        # 将数据获取函数作为回调传递给监控组件
        self.monitor.start_monitor(self.get_all_motors_data)
    
    def cleanup(self):
        """清理资源"""
        for motor in self.motors:
            self.controller.disable(motor)
        self.serial_device.close()
        print("串口已关闭")

def main():
    """主函数"""
    motor_system = MotorTestSystem()
    
    try:
        # 运行初始测试
        motor_system.run_initial_tests()
        
        # 运行实时监控
        motor_system.run_monitor()
        
    except Exception as e:
        print(f"发生错误: {e}")
    finally:
        # 清理资源
        motor_system.cleanup()

if __name__ == "__main__":
    main()