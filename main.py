import cv2
import time
import numpy as np
from adafruit_servokit import ServoKit

from weed_detector import WeedDetector
from get_img import GetImg
from navagate import Navagate
from spray_system import SpraySystem
from perspective_transformer import PerspectiveTransformer
from move_system import MoveSystem 

def main():

    video_path = "/home/deanlin/Desktop/MyProject/大專生計畫/Yolo_Detection/Weed_Data/Video/IMG_6387.MOV"
    MODEL_PATH = "/home/deanlin/Desktop/MyProject/大專生計畫/Yolo_Detection/yolo11n.pt"
    

    cam = GetImg(source=video_path) 
    detector = WeedDetector(MODEL_PATH)
    road = Navagate()
    
    src_points = [[208, 0], [387, 0], [520, 476], [90, 480]] # 設定拉伸位置 左上->右上->右下->左下
    transform = PerspectiveTransformer(points=src_points, width=640, height=480)
    kit = ServoKit(channels=16)
    spray_sys = SpraySystem(kit)
    spray_sys.roi_set(x_min=200, x_max=440, y_min=300, y_max=480)
    move = MoveSystem(kit) 


    last_calc_time = 0
    interval = 0.5   # 做導航的週期 (測試後需更正)
    move_degree = 0.0
    turn_times = 0   # 記錄轉彎次數
    
    BLIND_MOVE_DURATION = 2.0     # 噴灑後盲走秒數(測試後需更正)
    TURN_THRESHOLD_PIXELS = 1000  # 轉彎門檻 (白色像素低於此值代表該轉彎了)(測試後需更正)

    print("系統啟動... 'q' 退出")

    while True:
        ret, frame = cam.get_data()
        if not ret: break
        
        
        dets = detector.detect(frame) # 偵測雜草    
        action = spray_sys.run_logic(dets, transform) # 判斷是否需要噴灑
        
        if action == "SPRAY": # 除草模式
            move.stop()     
            spray_sys.spray() 
            spray_sys.target_list = [] # 清空ROI雜草資料
            move.go_straight(speed=50) # 向前一段距離，離開目前的ROI
            time.sleep(BLIND_MOVE_DURATION) 
            move.stop()
            for _ in range(5): cam.get_data()  # 清Buffer 
            spray_sys.state = spray_sys.STATE_NAVIGATE # 進入導航狀態


        else:   # 導航模式
            if time.time() - last_calc_time >= interval:
                move_degree,  white_pixels = road.get_direction_degree(frame, dets)
                last_calc_time = time.time()

                
                if white_pixels < TURN_THRESHOLD_PIXELS:   # 轉彎判別：如果前方白色pixel小於一定的量，代表植物的量太少
                    
                    move.turn(turn_times=turn_times)                    
                    turn_times += 1 # 用於判斷是左轉or右轉
                    last_calc_time = time.time()
                    for _ in range(5): cam.get_data() #清Buffer
                    
                else:  # 正常導航
                    move.move(move_degree, speed=50)

        if cv2.waitKey(1) == ord('q'):
            break

    cam.release()
    move.cleanup() # 記得清理 GPIO
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()