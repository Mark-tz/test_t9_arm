import sys
from PyQt6.QtWidgets import QApplication
from DM_Motor_Test import init_motors, test_motor, get_motor_status
from motor_gui_monitor import MotorGUIMonitor
from motor_config import MOTORS_CONFIG

class MotorTestSystemGUI:
    """带GUI的电机测试系统"""
    
    def __init__(self):
        self.motors, self.controller, self.serial_device = init_motors()
        self.gui_monitor = MotorGUIMonitor(motor_count=len(MOTORS_CONFIG))
        
        # 设置数据回调
        self.gui_monitor.setDataCallback(self.get_all_motors_data)
        # 设置使能回调
        self.gui_monitor.setEnableCallback(self.on_motor_enable_changed)
        # 设置位置指令回调
        self.gui_monitor.setPositionCommandCallback(self.on_position_command_changed)
    
    def on_motor_enable_changed(self, motor_id, enabled):
        """处理电机使能状态改变"""
        try:
            # motor_id是从1开始的，需要转换为索引
            motor_index = motor_id - 1
            if 0 <= motor_index < len(self.motors):
                motor = self.motors[motor_index]
                if enabled:
                    print(f"启用电机 {motor_id} (SlaveID: {motor.SlaveID})")
                    self.controller.enable(motor)
                else:
                    print(f"禁用电机 {motor_id} (SlaveID: {motor.SlaveID})")
                    self.controller.disable(motor)
            else:
                print(f"错误：电机ID {motor_id} 超出范围")
        except Exception as e:
            print(f"设置电机 {motor_id} 使能状态错误: {e}")
    
    def on_position_command_changed(self, motor_id, position):
        """处理位置指令改变"""
        try:
            # motor_id是从1开始的，需要转换为索引
            motor_index = motor_id - 1
            if 0 <= motor_index < len(self.motors):
                motor = self.motors[motor_index]
                # 将角度转换为弧度（如果需要）
                position_rad = position * 3.14159 / 180.0
                print(f"电机 {motor_id} 位置指令: {position:.1f}° ({position_rad:.3f} rad)")
                # 使用位置速度控制模式，速度设为0（纯位置控制）
                self.controller.controlMIT(motor, 50, 0.3, position_rad, 0.0, 0.0)
            else:
                print(f"错误：电机ID {motor_id} 超出范围")
        except Exception as e:
            print(f"发送电机 {motor_id} 位置指令错误: {e}")
    
    def run_initial_tests(self):
        """运行初始测试"""
        print("开始电机初始化测试...")
        
        # 测试每个电机
        for motor in self.motors:
            test_motor(self.controller, motor)
            # 注意：这里不自动使能，让用户通过GUI手动使能
            # self.controller.enable(motor)
        
        print("电机初始化完成! 请通过GUI界面手动使能电机。")
    
    def get_all_motors_data(self):
        """获取所有电机的实时数据"""
        positions = []
        velocities = []
        torques = []
        temperatures = []
        
        try:
            for motor in self.motors:
                pos, vel, torque, temp = get_motor_status(self.controller, motor)
                # 将弧度转换为角度显示
                pos_deg = pos * 180.0 / 3.14159 if pos is not None else 0.0
                vel_deg = vel * 180.0 / 3.14159 if vel is not None else 0.0
                positions.append(round(pos_deg, 2))
                velocities.append(round(vel_deg, 2))
                torques.append(round(torque, 2) if torque is not None else 0.0)
                temperatures.append(temp)
        except Exception as e:
            print(f"获取电机数据错误: {e}")
            # 返回默认值
            positions = [0.0] * len(self.motors)
            velocities = [0.0] * len(self.motors)
            torques = [0.0] * len(self.motors)
            temperatures = [[0.0,0.0]] * len(self.motors)
        
        return positions, velocities, torques, temperatures
    
    def show_gui(self):
        """显示GUI界面"""
        self.gui_monitor.show()
    
    def cleanup(self):
        """清理资源"""
        try:
            for motor in self.motors:
                self.controller.disable(motor)
            self.serial_device.close()
            print("串口已关闭")
        except Exception as e:
            print(f"清理资源错误: {e}")

def main():
    """主函数"""
    app = QApplication(sys.argv)
    
    motor_system = MotorTestSystemGUI()
    
    try:
        # 运行初始测试
        motor_system.run_initial_tests()
        
        # 显示GUI
        motor_system.show_gui()
        
        # 运行应用
        sys.exit(app.exec())
        
    except Exception as e:
        print(f"发生错误: {e}")
    finally:
        # 清理资源
        motor_system.cleanup()

if __name__ == "__main__":
    main()