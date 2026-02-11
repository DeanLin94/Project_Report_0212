import time
import threading
import Jetson.GPIO as GPIO

class MoveSystem:
    def __init__(self, kit):
        self.kit = kit

        # PCA9685 頻道設定(測試後需更正)
        self.LEFT_PWM_CH = 1   
        self.RIGHT_PWM_CH = 2  
        
        # Jetson Nano GPIO 腳位 (BOARD 編號) (測試後需更正)
        self.LEFT_DIR_PIN = 31 
        self.RIGHT_DIR_PIN = 33 
        
        # 初始化 GPIO
        GPIO.setmode(GPIO.BOARD)
        GPIO.setup([self.LEFT_DIR_PIN, self.RIGHT_DIR_PIN], GPIO.OUT, initial=GPIO.LOW)
        

        self.move_speed = 0    
        self.move_degree = 0   
        self.is_running = True


        self.thread = threading.Thread(target=self._control_loop)
        self.thread.daemon = True
        self.thread.start()


    def move(self, degree, speed=60): 
        self.move_speed = speed
        self.move_degree = degree

    def go_straight(self, speed=60): # 除草完直行，離開目前ROI
        self.move_speed = speed
        self.move_degree = 0

    def stop(self):
        self.move_speed = 0
        self.move_degree = 0


    def turn(self, turn_times, turn_duration=1.5, cross_duration=1.0):
        self.move.stop()
        
        if (turn_times % 2) == 0:
            turn_angle = 90  # 右轉
        else:
            turn_angle = -90 # 左轉

        self.move(degree=turn_angle, speed=60)
        time.sleep(turn_duration) # 等待硬體轉動
        self.go_straight(speed=50)
        time.sleep(cross_duration)
        self.move(degree=turn_angle, speed=60)
        time.sleep(turn_duration) # 等待硬體轉動
        self.stop()
        time.sleep(1.0)


    def _control_loop(self):
        while self.is_running:
            current_speed = self.move_speed
            current_degree = self.move_degree
            left_dir = GPIO.LOW
            right_dir = GPIO.LOW

            # 停止
            if current_speed == 0:
                l_pwr, r_pwr = 0, 0
                
            # 轉向(測試後需補齊)
            elif current_degree == 90: # 右自轉
                l_pwr, r_pwr = current_speed, current_speed 
                left_dir = GPIO.LOW          
                right_dir = GPIO.HIGH        
            elif current_degree == -90: # 左自轉
                l_pwr, r_pwr = current_speed, current_speed
                left_dir = GPIO.HIGH        
                right_dir = GPIO.LOW         
            
            # 移動方式寫死 (測試後需補齊)
            elif current_degree > 20:    
                l_pwr, r_pwr = current_speed * 1.0, current_speed * 0.2
            elif current_degree > 5:     
                l_pwr, r_pwr = current_speed * 0.9, current_speed * 0.6
            elif current_degree < -20:   
                l_pwr, r_pwr = current_speed * 0.2, current_speed * 1.0
            elif current_degree < -5:    
                l_pwr, r_pwr = current_speed * 0.6, current_speed * 0.9

            # 直行
            else: 
                l_pwr, r_pwr = current_speed, current_speed


            GPIO.output(self.LEFT_DIR_PIN, left_dir)
            GPIO.output(self.RIGHT_DIR_PIN, right_dir)
            
            l_val = max(0, min(180, (l_pwr / 100.0) * 180))
            r_val = max(0, min(180, (r_pwr / 100.0) * 180))
            
            self.kit.servo[self.LEFT_PWM_CH].angle = l_val
            self.kit.servo[self.RIGHT_PWM_CH].angle = r_val
            
            time.sleep(0.05)

    def cleanup(self):
        self.is_running = False
        self.stop()
        GPIO.cleanup()