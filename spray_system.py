import time
import cv2
import numpy as np
import math
from adafruit_servokit import ServoKit

class SpraySystem:

    STATE_NAVIGATE = 0  # 搜尋與導航模式
    STATE_SPRAY = 1     # 噴灑模式
    
    def __init__(self, kit):
        # self.pump_pin = 18
        self.state = self.STATE_NAVIGATE
        self.target_list = []

        # Servo 脈衝與頻道設定
        self.min_pulse = 500
        self.max_pulse = 2500
        self.servo_channel = 0
        
        # 噴灑區域ROI設定
        self.x_min, self.x_max = 200, 440
        self.y_min, self.y_max = 300, 480

        # 硬體初始化
        self.kit = kit
        self.servo = self.kit.servo[self.servo_channel]
        self.servo.set_pulse_width_range(self.min_pulse, self.max_pulse)
        
        # 初始角度
        self.servo.angle = 0
        

    def roi_set(self, x_min, x_max, y_min, y_max):  # 噴灑區ROI設定
        self.x_min, self.x_max, self.y_min, self.y_max = x_min, x_max, y_min, y_max

    def _is_in_zone(self, x, y): # 檢查雜草是否在噴灑範圍內
        return (self.x_min <= x <= self.x_max) and (self.y_min <= y <= self.y_max)

    def _calculate_degree(self, target_x, target_y, robot_x=320, robot_y=480): # 計算在ROI內的雜草在拉伸後影像中的角度
        dx = target_x - robot_x
        dy = robot_y - target_y 
        if dy == 0: return 0.0
        angle_rad = math.atan2(dx, dy)
        return round(math.degrees(angle_rad), 2)

    def run_logic(self, dets, transformer):
        self.target_list = [] # 每幀清空舊目標
        
        if dets:
            
            raw_points = [[(d['box'][0] + d['box'][2]) // 2, d['box'][3]] for d in dets]
            pts_np = np.array(raw_points, dtype=np.float32)
            bev_points = transformer.transform_points(pts_np)

            # 2. 檢查是否有目標在 ROI
            found = False
            for p in bev_points:
                bx, by = int(p[0]), int(p[1])
                if self._is_in_zone(bx, by):
                    # 計算該目標的角度
                    target_degree = self._calculate_degree(bx, by)
                    self.target_list.append(target_degree)
                    found = True
            
            if found:
                self.state = self.STATE_SPRAY
                return "SPRAY"

        return "NAVIGATE"

    def spray(self):
        for deg in self.target_list: # 取ROI內所有雜草的座標角度
            self.servo_control(deg)
            self.pump_control()           
        self.servo_release()

        

    def servo_control(self, target_degree):
        servo_angle = target_degree + 90  # 使角度在 0~180 範圍內
        servo_angle = max(0, min(180, servo_angle))  # 防角度超過報錯      
        self.servo.angle = servo_angle
        time.sleep(0.5) # 等待馬達轉動到位
        
    def servo_release(self):
        self.servo.angle = 0  
        time.sleep(0.5)        
        self.servo.angle = None 


        
    def pump_control(self): # 尚未處理
        pass
            




    def draw_hud(self, frame, move_degree=0.0): # 輔助測試 （可刪除）
        display = frame.copy()
        
        if self.state == self.STATE_NAVIGATE:
            color, text = (0, 255, 0), "NAVIGATE"
        else:
            color, text = (0, 0, 255), "SPRAYING..."

        # 畫出 ROI 框
        cv2.rectangle(display, (self.x_min, self.y_min), (self.x_max, self.y_max), color, 2)
        cv2.putText(display, f"MODE: {text}", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        
        if self.state == self.STATE_NAVIGATE:
            cv2.putText(display, f"Nav Degree: {move_degree:.1f}", (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
            
        return display