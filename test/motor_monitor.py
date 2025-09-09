import time
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.align import Align
from motor_config import (
    REFRESH_RATE, 
    POSITION_WARNING_THRESHOLD, 
    POSITION_DANGER_THRESHOLD,
    VELOCITY_WARNING_THRESHOLD, 
    VELOCITY_DANGER_THRESHOLD,
    TORQUE_WARNING_THRESHOLD, 
    TORQUE_DANGER_THRESHOLD
)

class MotorMonitor:
    """电机状态监控显示组件"""
    
    def __init__(self, motor_count=7):
        self.console = Console()
        self.motor_count = motor_count
        self.is_running = False
    
    def create_motor_table(self):
        """创建电机状态表格"""
        table = Table(title="机器人电机状态监控", show_header=True, header_style="bold magenta")
        
        # 添加列标题
        table.add_column("参数", style="cyan", no_wrap=True, width=8)
        for i in range(1, self.motor_count + 1):
            table.add_column(f"电机{i}", justify="center", style="green", width=10)
        
        return table
    
    def format_value_with_color(self, value, warning_threshold, danger_threshold):
        """根据阈值给数值添加颜色"""
        if abs(value) > danger_threshold:
            return f"[red]{value}[/red]"
        elif abs(value) > warning_threshold:
            return f"[yellow]{value}[/yellow]"
        else:
            return f"[green]{value}[/green]"
    
    def create_updated_table(self, positions, velocities, torques):
        """创建包含最新数据的表格"""
        table = self.create_motor_table()
        
        # 添加位置行
        position_row = ["位置(°)"]
        for pos in positions:
            formatted_pos = self.format_value_with_color(
                pos, POSITION_WARNING_THRESHOLD, POSITION_DANGER_THRESHOLD
            )
            position_row.append(formatted_pos)
        table.add_row(*position_row)
        
        # 添加速度行
        velocity_row = ["速度(°/s)"]
        for vel in velocities:
            formatted_vel = self.format_value_with_color(
                vel, VELOCITY_WARNING_THRESHOLD, VELOCITY_DANGER_THRESHOLD
            )
            velocity_row.append(formatted_vel)
        table.add_row(*velocity_row)
        
        # 添加力矩行
        torque_row = ["力矩(Nm)"]
        for torque in torques:
            formatted_torque = self.format_value_with_color(
                torque, TORQUE_WARNING_THRESHOLD, TORQUE_DANGER_THRESHOLD
            )
            torque_row.append(formatted_torque)
        table.add_row(*torque_row)
        
        return table
    
    def start_monitor(self, data_callback):
        """启动监控显示
        
        Args:
            data_callback: 回调函数，应返回 (positions, velocities, torques) 元组
        """
        self.console.print("[bold blue]机器人电机监控系统启动中...[/bold blue]")
        self.console.print("[dim]按 Ctrl+C 退出[/dim]")
        time.sleep(1)
        
        self.is_running = True
        
        try:
            with Live(console=self.console, refresh_per_second=REFRESH_RATE) as live:
                while self.is_running:
                    # 获取数据
                    positions, velocities, torques = data_callback()
                    
                    # 创建表格
                    table = self.create_updated_table(positions, velocities, torques)
                    live.update(Align.center(table))
                    
                    time.sleep(1/REFRESH_RATE)
                    
        except KeyboardInterrupt:
            self.console.print("\n[bold red]监控系统已停止[/bold red]")
        finally:
            self.is_running = False
    
    def stop_monitor(self):
        """停止监控"""
        self.is_running = False
    
    def print_info(self, message, style="bold blue"):
        """打印信息"""
        self.console.print(f"[{style}]{message}[/{style}]")