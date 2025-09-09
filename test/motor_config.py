import yaml
import os
from DM_CAN import DM_Motor_Type

# 默认配置
DEFAULT_CONFIG = {
    'motors': [
        {'type': 'DM10010L', 'slave_id': 0x01, 'master_id': 0x11},
        {'type': 'DM10010L', 'slave_id': 0x02, 'master_id': 0x12},
        {'type': 'DM4340_48V', 'slave_id': 0x03, 'master_id': 0x13},
        {'type': 'DM4340_48V', 'slave_id': 0x04, 'master_id': 0x14},
        {'type': 'DM4310_48V', 'slave_id': 0x05, 'master_id': 0x15},
        {'type': 'DM4310_48V', 'slave_id': 0x06, 'master_id': 0x16},
        {'type': 'DM4310_48V', 'slave_id': 0x07, 'master_id': 0x17},
    ],
    'serial': {
        'port': 'COM5',
        'baudrate': 921600,
        'timeout': 0.5
    },
    'display': {
        'refresh_rate': 30,
        'position_warning_threshold': 90,
        'position_danger_threshold': 150,
        'velocity_warning_threshold': 15,
        'velocity_danger_threshold': 30,
        'torque_warning_threshold': 4,
        'torque_danger_threshold': 7
    }
}

class MotorConfig:
    """轻量化配置管理器"""
    
    def __init__(self, config_file='motor_config.yaml'):
        self.config_file = config_file
        self.config = self._load_config()
    
    def _load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        else:
            # 首次运行，从默认配置生成yaml文件
            self._save_config(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()
    
    def _save_config(self, config=None):
        """保存配置到yaml文件"""
        if config is None:
            config = self.config
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
    
    def get_param(self, key_path):
        """获取参数值
        
        Args:
            key_path: 参数路径，如 'serial.port' 或 'motors.0.type'
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if key.isdigit():
                key = int(key)
            value = value[key]
        
        return value
    
    def set_param(self, key_path, value, save=True):
        """设置参数值
        
        Args:
            key_path: 参数路径，如 'serial.port' 或 'motors.0.slave_id'
            value: 新值
            save: 是否立即保存到文件
        """
        keys = key_path.split('.')
        config = self.config
        
        # 导航到目标位置
        for key in keys[:-1]:
            if key.isdigit():
                key = int(key)
            config = config[key]
        
        # 设置值
        final_key = keys[-1]
        if final_key.isdigit():
            final_key = int(final_key)
        config[final_key] = value
        
        if save:
            self._save_config()
    
    def save(self):
        """手动保存配置"""
        self._save_config()
    
    def get_motors_config(self):
        """获取电机配置，转换为DM_CAN格式"""
        motors_config = []
        motor_type_map = {
            'DM10010L': DM_Motor_Type.DM10010L,
            'DM4340_48V': DM_Motor_Type.DM4340_48V,
            'DM4310_48V': DM_Motor_Type.DM4310_48V,
        }
        
        for motor in self.config['motors']:
            motor_type = motor_type_map[motor['type']]
            motors_config.append([motor_type, motor['slave_id'], motor['master_id']])
        
        return motors_config

# 全局配置实例
config = MotorConfig()

# 兼容性接口 - 保持原有代码可用
MOTORS_CONFIG = config.get_motors_config()
SERIAL_PORT = config.get_param('serial.port')
SERIAL_BAUDRATE = config.get_param('serial.baudrate')
SERIAL_TIMEOUT = config.get_param('serial.timeout')
REFRESH_RATE = config.get_param('display.refresh_rate')
POSITION_WARNING_THRESHOLD = config.get_param('display.position_warning_threshold')
POSITION_DANGER_THRESHOLD = config.get_param('display.position_danger_threshold')
VELOCITY_WARNING_THRESHOLD = config.get_param('display.velocity_warning_threshold')
VELOCITY_DANGER_THRESHOLD = config.get_param('display.velocity_danger_threshold')
TORQUE_WARNING_THRESHOLD = config.get_param('display.torque_warning_threshold')
TORQUE_DANGER_THRESHOLD = config.get_param('display.torque_danger_threshold')

# 便捷函数
def get_param(key_path):
    """获取配置参数"""
    return config.get_param(key_path)

def set_param(key_path, value, save=True):
    """设置配置参数"""
    config.set_param(key_path, value, save)

def save_config():
    """保存配置"""
    config.save()