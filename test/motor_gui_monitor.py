import sys
import time
import yaml
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QGridLayout, QLabel, QSlider, QProgressBar, QGroupBox, QFrame, QPushButton
)
from PyQt6.QtCore import QTimer, Qt, pyqtSignal, QRect
from PyQt6.QtGui import QPainter, QPen, QColor, QFont
import pyqtgraph as pg
from collections import deque
import math

class CircularGauge(QWidget):
    """圆形仪表盘组件"""
    
    def __init__(self, title="", min_val=-180, max_val=180, unit="°", parent=None):
        super().__init__(parent)
        self.title = title
        self.min_val = min_val
        self.max_val = max_val
        self.unit = unit
        self.value = 0
        self.setMinimumSize(150, 150)
        
    def setValue(self, value):
        self.value = max(self.min_val, min(self.max_val, value))
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 计算中心和半径
        center_x = self.width() // 2
        center_y = self.height() // 2
        radius = min(center_x, center_y) - 20
        
        # 绘制外圆 - 使用drawEllipse而不是drawCircle
        painter.setPen(QPen(QColor(100, 100, 100), 3))
        painter.drawEllipse(center_x - radius, center_y - radius, radius * 2, radius * 2)
        
        # 绘制刻度
        painter.setPen(QPen(QColor(150, 150, 150), 1))
        for i in range(0, 360, 30):
            angle = math.radians(i - 90)
            x1 = center_x + (radius - 10) * math.cos(angle)
            y1 = center_y + (radius - 10) * math.sin(angle)
            x2 = center_x + radius * math.cos(angle)
            y2 = center_y + radius * math.sin(angle)
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))
        
        # 绘制指针
        value_angle = ((self.value - self.min_val) / (self.max_val - self.min_val)) * 270 - 135
        angle = math.radians(value_angle)
        
        # 根据数值设置指针颜色
        if abs(self.value) > abs(self.max_val) * 0.8:
            color = QColor(255, 0, 0)  # 红色
        elif abs(self.value) > abs(self.max_val) * 0.6:
            color = QColor(255, 165, 0)  # 橙色
        else:
            color = QColor(0, 255, 0)  # 绿色
            
        painter.setPen(QPen(color, 4))
        pointer_x = center_x + (radius - 30) * math.cos(angle)
        pointer_y = center_y + (radius - 30) * math.sin(angle)
        painter.drawLine(center_x, center_y, int(pointer_x), int(pointer_y))
        
        # 绘制中心点 - 使用drawEllipse绘制小圆
        painter.setBrush(color)
        painter.drawEllipse(center_x - 5, center_y - 5, 10, 10)
        
        # 绘制标题和数值
        painter.setPen(QPen(QColor(0, 0, 0), 1))
        painter.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        painter.drawText(10, 20, self.title)
        
        painter.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        value_text = f"{self.value:.1f}{self.unit}"
        painter.drawText(center_x - 30, center_y + radius - 10, value_text)

class MotorWidget(QWidget):
    """单个电机的监控组件"""
    
    # 信号定义
    enableChanged = pyqtSignal(int, bool)  # motor_id, enabled
    positionCommandChanged = pyqtSignal(int, float)  # motor_id, position
    
    def __init__(self, motor_id, parent=None):
        super().__init__(parent)
        self.motor_id = motor_id
        self.is_enabled = False
        self.current_position = 0.0  # 当前反馈位置
        
        # 位置范围记录
        self.position_min = None
        self.position_max = None
        self.range_recording = False  # 是否正在记录范围
        
        self.setupUI()
        
    def setupUI(self):
        layout = QVBoxLayout()
        
        # 电机标题
        title = QLabel(f"电机 {self.motor_id}")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-weight: bold; font-size: 14px; color: #2c3e50;")
        layout.addWidget(title)
        
        # 使能按钮和范围记录控制
        control_layout = QHBoxLayout()
        
        # 使能按钮
        control_layout.addWidget(QLabel("使能:"))
        self.enable_button = QPushButton("禁用")
        self.enable_button.setCheckable(True)
        self.enable_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                padding: 5px 15px;
                border-radius: 3px;
                font-weight: bold;
            }
            QPushButton:checked {
                background-color: #27ae60;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:checked:hover {
                background-color: #229954;
            }
        """)
        self.enable_button.clicked.connect(self.onEnableToggle)
        control_layout.addWidget(self.enable_button)
        
        # 范围显示标签
        self.range_label = QLabel("范围: 未记录")
        self.range_label.setStyleSheet("color: #7f8c8d; font-size: 10px;")
        control_layout.addWidget(self.range_label)
        
        control_layout.addStretch()
        layout.addLayout(control_layout)
        
        # 位置指令滑块（最上方）
        cmd_layout = QGridLayout()
        cmd_layout.addWidget(QLabel("位置指令:"), 0, 0)
        self.position_cmd_slider = QSlider(Qt.Orientation.Horizontal)
        self.position_cmd_slider.setRange(-1800, 1800)  # -180.0 to 180.0 * 10
        self.position_cmd_slider.setValue(0)
        self.position_cmd_slider.setEnabled(False)  # 初始禁用
        self.position_cmd_slider.valueChanged.connect(self.onPositionCommandChanged)
        cmd_layout.addWidget(self.position_cmd_slider, 0, 1)
        self.position_cmd_label = QLabel("0.0°")
        self.position_cmd_label.setMinimumWidth(60)  # 设置固定最小宽度
        self.position_cmd_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # 居中对齐
        cmd_layout.addWidget(self.position_cmd_label, 0, 2)
        layout.addLayout(cmd_layout)
        
        # 仪表盘布局
        gauges_layout = QHBoxLayout()
        
        # 位置仪表盘
        self.position_gauge = CircularGauge("位置", -180, 180, "°")
        gauges_layout.addWidget(self.position_gauge)
        
        # 速度仪表盘
        self.velocity_gauge = CircularGauge("速度", -50, 50, "°/s")
        gauges_layout.addWidget(self.velocity_gauge)
        
        # 力矩仪表盘
        self.torque_gauge = CircularGauge("力矩", -10, 10, "Nm")
        gauges_layout.addWidget(self.torque_gauge)
        
        layout.addLayout(gauges_layout)
        
        # 反馈滑块显示
        sliders_layout = QGridLayout()
        
        # 位置反馈滑块
        sliders_layout.addWidget(QLabel("位置反馈:"), 0, 0)
        self.position_slider = QSlider(Qt.Orientation.Horizontal)
        self.position_slider.setRange(-1800, 1800)  # -180.0 to 180.0 * 10
        self.position_slider.setEnabled(False)
        sliders_layout.addWidget(self.position_slider, 0, 1)
        self.position_label = QLabel("0.0°")
        self.position_label.setMinimumWidth(60)  # 设置固定最小宽度
        self.position_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # 居中对齐
        sliders_layout.addWidget(self.position_label, 0, 2)
        
        # 速度滑块
        sliders_layout.addWidget(QLabel("速度:"), 1, 0)
        self.velocity_slider = QSlider(Qt.Orientation.Horizontal)
        self.velocity_slider.setRange(-500, 500)  # -50.0 to 50.0 * 10
        self.velocity_slider.setEnabled(False)
        sliders_layout.addWidget(self.velocity_slider, 1, 1)
        self.velocity_label = QLabel("0.0°/s")
        self.velocity_label.setMinimumWidth(60)  # 设置固定最小宽度
        self.velocity_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # 居中对齐
        sliders_layout.addWidget(self.velocity_label, 1, 2)
        
        # 在MotorWidget类中添加温度显示组件
        
        # 在setupUI方法中，在力矩滑块之后添加温度显示部分
        # 力矩滑块
        sliders_layout.addWidget(QLabel("力矩:"), 2, 0)
        self.torque_slider = QSlider(Qt.Orientation.Horizontal)
        self.torque_slider.setRange(-100, 100)  # -10.0 to 10.0 * 10
        self.torque_slider.setEnabled(False)
        sliders_layout.addWidget(self.torque_slider, 2, 1)
        self.torque_label = QLabel("0.0Nm")
        self.torque_label.setMinimumWidth(60)  # 设置固定最小宽度
        self.torque_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # 居中对齐
        sliders_layout.addWidget(self.torque_label, 2, 2)
        
        # MOS温度显示
        sliders_layout.addWidget(QLabel("MOS温度:"), 3, 0)
        self.mos_temp_progress = QProgressBar()
        self.mos_temp_progress.setRange(0, 100)  # 0-100°C
        self.mos_temp_progress.setValue(25)  # 默认值
        self.mos_temp_progress.setTextVisible(True)
        self.mos_temp_progress.setFormat("%v°C")
        sliders_layout.addWidget(self.mos_temp_progress, 3, 1)
        self.mos_temp_label = QLabel("25.0°C")
        self.mos_temp_label.setMinimumWidth(60)  # 设置固定最小宽度
        self.mos_temp_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # 居中对齐
        sliders_layout.addWidget(self.mos_temp_label, 3, 2)
        
        # 线圈温度显示
        sliders_layout.addWidget(QLabel("线圈温度:"), 4, 0)
        self.coil_temp_progress = QProgressBar()
        self.coil_temp_progress.setRange(0, 100)  # 0-100°C
        self.coil_temp_progress.setValue(25)  # 默认值
        self.coil_temp_progress.setTextVisible(True)
        self.coil_temp_progress.setFormat("%v°C")
        sliders_layout.addWidget(self.coil_temp_progress, 4, 1)
        self.coil_temp_label = QLabel("25.0°C")
        self.coil_temp_label.setMinimumWidth(60)  # 设置固定最小宽度
        self.coil_temp_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # 居中对齐
        sliders_layout.addWidget(self.coil_temp_label, 4, 2)
        layout.addLayout(sliders_layout)
        
        # 设置样式
        self.setStyleSheet("""
            QWidget {
                background-color: #ecf0f1;
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                margin: 2px;
            }
            QLabel {
                color: #2c3e50;
                background-color: #ffffff;
                border: 1px solid #bdc3c7;
                border-radius: 3px;
                padding: 2px 4px;
                font-weight: bold;
            }
            QSlider::groove:horizontal {
                height: 6px;
                background: #bdc3c7;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #3498db;
                width: 16px;
                border-radius: 8px;
                margin: -5px 0;
            }
            QSlider:disabled::handle:horizontal {
                background: #95a5a6;
            }
        """)
        
        self.setLayout(layout)
    
    def onEnableToggle(self, checked):
        """使能按钮切换事件"""
        self.is_enabled = checked
        if checked:
            self.enable_button.setText("启用")
            self.position_cmd_slider.setEnabled(True)
            # 停止范围记录
            self.range_recording = False
        else:
            self.enable_button.setText("禁用")
            self.position_cmd_slider.setEnabled(False)
            # 非自锁状态下，指令slider同步到当前反馈位置
            self.position_cmd_slider.setValue(int(self.current_position * 10))
            self.position_cmd_label.setText(f"{self.current_position:.1f}°")
            # 开始范围记录
            self.range_recording = True
            self.position_min = self.current_position
            self.position_max = self.current_position
        
        # 发射信号
        self.enableChanged.emit(self.motor_id, checked)
    
    def onPositionCommandChanged(self, value):
        """位置指令改变事件"""
        position = value / 10.0
        self.position_cmd_label.setText(f"{position:.1f}°")
        if self.is_enabled:
            self.positionCommandChanged.emit(self.motor_id, position)
    
    # 修改updateData方法以处理温度数据
    def updateData(self, position, velocity, torque, temperature):
        """更新电机数据"""
        self.current_position = position
        
        # 更新位置范围记录（仅在非自锁状态下）
        if self.range_recording and not self.is_enabled:
            if self.position_min is None or position < self.position_min:
                self.position_min = position
            if self.position_max is None or position > self.position_max:
                self.position_max = position
            
            # 更新范围显示
            range_text = f"范围: {self.position_min:.1f}° ~ {self.position_max:.1f}°"
            self.range_label.setText(range_text)
        
        # 更新仪表盘
        self.position_gauge.setValue(position)
        self.velocity_gauge.setValue(velocity)
        self.torque_gauge.setValue(torque)
        
        # 更新反馈滑块
        self.position_slider.setValue(int(position * 10))
        self.velocity_slider.setValue(int(velocity * 10))
        self.torque_slider.setValue(int(torque * 10))
        
        # 更新反馈标签
        self.position_label.setText(f"{position:.1f}°")
        self.velocity_label.setText(f"{velocity:.1f}°/s")
        self.torque_label.setText(f"{torque:.1f}Nm")
        
        # 更新温度显示
        if temperature and len(temperature) >= 2:
            mos_temp = temperature[0]
            coil_temp = temperature[1]
            
            # 更新MOS温度
            self.mos_temp_progress.setValue(int(mos_temp))
            self.mos_temp_label.setText(f"{mos_temp:.1f}°C")
            
            # 根据温度设置颜色
            if mos_temp > 80:
                self.mos_temp_progress.setStyleSheet("QProgressBar::chunk { background-color: #e74c3c; }")
            elif mos_temp > 60:
                self.mos_temp_progress.setStyleSheet("QProgressBar::chunk { background-color: #f39c12; }")
            else:
                self.mos_temp_progress.setStyleSheet("QProgressBar::chunk { background-color: #2ecc71; }")
            
            # 更新线圈温度
            self.coil_temp_progress.setValue(int(coil_temp))
            self.coil_temp_label.setText(f"{coil_temp:.1f}°C")
            
            # 根据温度设置颜色
            if coil_temp > 80:
                self.coil_temp_progress.setStyleSheet("QProgressBar::chunk { background-color: #e74c3c; }")
            elif coil_temp > 60:
                self.coil_temp_progress.setStyleSheet("QProgressBar::chunk { background-color: #f39c12; }")
            else:
                self.coil_temp_progress.setStyleSheet("QProgressBar::chunk { background-color: #2ecc71; }")
        
        # 如果未使能，同步指令slider到反馈位置
        if not self.is_enabled:
            self.position_cmd_slider.setValue(int(position * 10))
            self.position_cmd_label.setText(f"{position:.1f}°")
    
    def getPositionRange(self):
        """获取记录的位置范围"""
        if self.position_min is not None and self.position_max is not None:
            return {
                'min': float(self.position_min),
                'max': float(self.position_max),
                'range': float(self.position_max - self.position_min)
            }
        return None
    
    def resetPositionRange(self):
        """重置位置范围记录"""
        self.position_min = None
        self.position_max = None
        self.range_label.setText("范围: 未记录")

class MotorGUIMonitor(QMainWindow):
    """电机GUI监控主窗口"""
    
    def __init__(self, motor_count=7):
        super().__init__()
        self.motor_count = motor_count
        self.motor_widgets = []
        self.data_callback = None
        self.enable_callback = None
        self.position_command_callback = None
        
        # 历史数据存储（用于图表）
        self.history_length = 100
        self.time_data = deque(maxlen=self.history_length)
        self.position_history = [deque(maxlen=self.history_length) for _ in range(motor_count)]
        self.velocity_history = [deque(maxlen=self.history_length) for _ in range(motor_count)]
        self.torque_history = [deque(maxlen=self.history_length) for _ in range(motor_count)]
        
        self.setupUI()
        self.setupTimer()
        
    def setupUI(self):
        self.setWindowTitle("机器人电机监控系统")
        self.setGeometry(100, 100, 1400, 900)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        
        # 标题和控制按钮
        header_layout = QHBoxLayout()
        
        title = QLabel("机器人电机实时监控")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            font-size: 24px; 
            font-weight: bold; 
            color: #2c3e50; 
            padding: 10px;
            background-color: #ecf0f1;
            border: 2px solid #3498db;
            border-radius: 10px;
            margin: 5px;
        """)
        header_layout.addWidget(title)
        
        # 保存限制按钮
        self.save_limit_button = QPushButton("保存位置限制")
        self.save_limit_button.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #e67e22;
            }
            QPushButton:pressed {
                background-color: #d35400;
            }
        """)
        self.save_limit_button.clicked.connect(self.saveLimitsToYaml)
        header_layout.addWidget(self.save_limit_button)
        
        main_layout.addLayout(header_layout)
        
        # 电机网格布局
        motors_frame = QFrame()
        motors_layout = QGridLayout()
        
        # 创建电机组件
        for i in range(self.motor_count):
            motor_widget = MotorWidget(i + 1)
            # 连接信号
            motor_widget.enableChanged.connect(self.onMotorEnableChanged)
            motor_widget.positionCommandChanged.connect(self.onPositionCommandChanged)
            self.motor_widgets.append(motor_widget)
            row = i // 3
            col = i % 3
            motors_layout.addWidget(motor_widget, row, col)
        
        motors_frame.setLayout(motors_layout)
        main_layout.addWidget(motors_frame)
        
        # 实时图表
        self.setupCharts(main_layout)
        
        central_widget.setLayout(main_layout)
        
        # 设置主窗口样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f8f9fa;
            }
        """)
    
    def onMotorEnableChanged(self, motor_id, enabled):
        """电机使能状态改变"""
        print(f"电机 {motor_id} 使能状态: {enabled}")
        if self.enable_callback:
            self.enable_callback(motor_id, enabled)
    
    def onPositionCommandChanged(self, motor_id, position):
        """位置指令改变"""
        print(f"电机 {motor_id} 位置指令: {position:.1f}°")
        if self.position_command_callback:
            self.position_command_callback(motor_id, position)
    
    def saveLimitsToYaml(self):
        """保存位置限制到YAML文件"""
        try:
            # 收集所有电机的位置范围数据
            limits_data = {}
            has_data = False
            
            for widget in self.motor_widgets:
                range_data = widget.getPositionRange()
                if range_data:
                    limits_data[f'motor_{widget.motor_id}'] = {
                        'position_limit_min': range_data['min'],
                        'position_limit_max': range_data['max'],
                        'position_range': range_data['range'],
                        'recorded_time': time.strftime('%Y-%m-%d %H:%M:%S')
                    }
                    has_data = True
            
            if not has_data:
                print("没有记录到位置范围数据")
                return
            
            # 读取现有的配置文件
            config_file = 'motor_config.yaml'
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f) or {}
            else:
                config = {}
            
            # 添加或更新位置限制数据
            if 'position_limits' not in config:
                config['position_limits'] = {}
            
            config['position_limits'].update(limits_data)
            
            # 保存到文件
            with open(config_file, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, default_flow_style=False, allow_unicode=True, indent=2)
            
            print(f"位置限制已保存到 {config_file}")
            print(f"保存了 {len(limits_data)} 个电机的位置范围数据")
            
            # 重置所有电机的范围记录
            for widget in self.motor_widgets:
                widget.resetPositionRange()
                
        except Exception as e:
            print(f"保存位置限制时出错: {e}")
    
    def setupCharts(self, main_layout):
        """设置实时图表"""
        charts_group = QGroupBox("实时数据图表")
        charts_layout = QHBoxLayout()
        
        # 位置图表
        self.position_plot = pg.PlotWidget(title="位置 (°)")
        self.position_plot.setLabel('left', '位置', '°')
        self.position_plot.setLabel('bottom', '时间', 's')
        self.position_plot.showGrid(True, True)
        charts_layout.addWidget(self.position_plot)
        
        # 速度图表
        self.velocity_plot = pg.PlotWidget(title="速度 (°/s)")
        self.velocity_plot.setLabel('left', '速度', '°/s')
        self.velocity_plot.setLabel('bottom', '时间', 's')
        self.velocity_plot.showGrid(True, True)
        charts_layout.addWidget(self.velocity_plot)
        
        # 力矩图表
        self.torque_plot = pg.PlotWidget(title="力矩 (Nm)")
        self.torque_plot.setLabel('left', '力矩', 'Nm')
        self.torque_plot.setLabel('bottom', '时间', 's')
        self.torque_plot.showGrid(True, True)
        charts_layout.addWidget(self.torque_plot)
        
        charts_group.setLayout(charts_layout)
        main_layout.addWidget(charts_group)
        
        # 初始化图表曲线
        colors = ['#e74c3c', '#3498db', '#2ecc71', '#f39c12', '#9b59b6', '#1abc9c', '#34495e']
        self.position_curves = []
        self.velocity_curves = []
        self.torque_curves = []
        
        for i in range(self.motor_count):
            color = colors[i % len(colors)]
            self.position_curves.append(self.position_plot.plot(pen=color, name=f'电机{i+1}'))
            self.velocity_curves.append(self.velocity_plot.plot(pen=color, name=f'电机{i+1}'))
            self.torque_curves.append(self.torque_plot.plot(pen=color, name=f'电机{i+1}'))
    
    def setupTimer(self):
        """设置定时器"""
        self.timer = QTimer()
        self.timer.timeout.connect(self.updateData)
        self.timer.start(33)  # 30Hz 刷新率
        
        self.start_time = time.time()
    
    def setDataCallback(self, callback):
        """设置数据回调函数"""
        self.data_callback = callback
    
    def setEnableCallback(self, callback):
        """设置使能回调函数"""
        self.enable_callback = callback
    
    def setPositionCommandCallback(self, callback):
        """设置位置指令回调函数"""
        self.position_command_callback = callback
    
    def updateData(self):
        """更新数据显示"""
        if self.data_callback is None:
            return
            
        try:
            # 获取数据
            positions, velocities, torques, temperatures = self.data_callback()
            
            # 更新电机组件
            for i, widget in enumerate(self.motor_widgets):
                if i < len(positions):
                    widget.updateData(positions[i], velocities[i], torques[i], temperatures[i])
            
            # 更新历史数据
            current_time = time.time() - self.start_time
            self.time_data.append(current_time)
            
            for i in range(min(len(positions), self.motor_count)):
                self.position_history[i].append(positions[i])
                self.velocity_history[i].append(velocities[i])
                self.torque_history[i].append(torques[i])
            
            # 更新图表
            self.updateCharts()
            
        except Exception as e:
            print(f"数据更新错误: {e}")
    
    def updateCharts(self):
        """更新图表显示"""
        if len(self.time_data) < 2:
            return
            
        time_array = list(self.time_data)
        
        for i in range(self.motor_count):
            if len(self.position_history[i]) > 0:
                self.position_curves[i].setData(time_array, list(self.position_history[i]))
                self.velocity_curves[i].setData(time_array, list(self.velocity_history[i]))
                self.torque_curves[i].setData(time_array, list(self.torque_history[i]))

# 使用示例和测试
if __name__ == "__main__":
    import random
    
    # 修改测试代码中的mock_data_callback函数，添加温度数据
    def mock_data_callback():
        """模拟数据回调函数"""
        positions = [random.uniform(-180, 180) for _ in range(7)]
        velocities = [random.uniform(-50, 50) for _ in range(7)]
        torques = [random.uniform(-10, 10) for _ in range(7)]
        # 为每个电机添加温度数据 [MOS温度, 线圈温度]
        temperatures = [[random.uniform(20, 90), random.uniform(20, 90)] for _ in range(7)]
        return positions, velocities, torques, temperatures
    
    def mock_enable_callback(motor_id, enabled):
        """模拟使能回调函数"""
        print(f"设置电机 {motor_id} 使能状态: {enabled}")
    
    def mock_position_command_callback(motor_id, position):
        """模拟位置指令回调函数"""
        print(f"发送电机 {motor_id} 位置指令: {position:.1f}°")
    
    app = QApplication(sys.argv)
    
    # 创建监控窗口
    monitor = MotorGUIMonitor(motor_count=7)
    monitor.setDataCallback(mock_data_callback)
    monitor.setEnableCallback(mock_enable_callback)
    monitor.setPositionCommandCallback(mock_position_command_callback)
    monitor.show()
    
    sys.exit(app.exec())