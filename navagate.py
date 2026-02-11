import cv2
import numpy as np
import math
from perspective_transformer import PerspectiveTransformer

class Navagate:
    def __init__(self, width=640, height=480):
        self.transformer = PerspectiveTransformer(width=width, height=height)
        self.w, self.h = width, height
        self.mid_x = width // 2
        self.kernel = np.ones((9, 3), np.uint8)
        self.sample_step, self.block_size = 8, 12

    def _get_clean_mask(self, frame, raw_dets):
        corrected_frame = self.transformer.transform_image(frame)
        img_hsv = cv2.cvtColor(corrected_frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(img_hsv, np.array([35, 40, 40]), np.array([80, 255, 255]))
        if raw_dets:
            pts = []
            for d in raw_dets:
                x1, y1, x2, y2 = d['box']
                pts.extend([[x1, y1], [x2, y2]])
            trans_pts = self.transformer.transform_points(np.array(pts))
            
            for i in range(len(raw_dets)):
                ix1, iy1 = int(round(max(0, trans_pts[i*2][0]))), int(round(max(0, trans_pts[i*2][1])))
                ix2, iy2 = int(round(min(self.w, trans_pts[i*2+1][0]))), int(round(min(self.h, trans_pts[i*2+1][1])))
                cv2.rectangle(mask, (ix1, iy1), (ix2, iy2), 0, -1)
        
        return cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.kernel)

    def get_direction_degree(self, frame, raw_dets):
        clean_mask = self._get_clean_mask(frame, raw_dets)

        top_limit = self.h // 3
        top_area = clean_mask[0:top_limit, :] 
        area_white_pixels = cv2.countNonZero(top_area)
        final_points = []
        buffer_x = []
        for y in range(self.h - 1, 0, -self.sample_step):
            row = clean_mask[y, :]
            white_pixels = np.where(row > 0)[0]
            current_x = self.mid_x
            if len(white_pixels) > 0:
                L, R = white_pixels[white_pixels < self.mid_x], white_pixels[white_pixels > self.mid_x]
                if len(L) > 0 and len(R) > 0: current_x = (L[-1] + R[0]) // 2
                elif len(L) > 0: current_x = (L[-1] + self.w) // 2
                elif len(R) > 0: current_x = (0 + R[0]) // 2
            
            buffer_x.append(current_x)
            if len(buffer_x) == self.block_size:
                final_points.append([int(np.mean(buffer_x)), y])
                buffer_x = []

        if len(final_points) < 2: 
            return 0.0, area_white_pixels
        
        pts_np = np.array(final_points)
        fit = np.polyfit(pts_np[:, 1], pts_np[:, 0], 1)
        dx = (fit[0] * 0 + fit[1]) - (fit[0] * self.h + fit[1])
        degree = round(math.degrees(math.atan2(dx, self.h)), 2)
        
        # 回傳：角度, 白色像素量
        return degree, area_white_pixels