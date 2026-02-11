import cv2
import numpy as np

class PerspectiveTransformer:
    def __init__(self, points=None, width=640, height=480):
        if points is None:
            self.src_pts = np.float32([[208, 0], [387, 0], [520, 476], [90, 480]])   #定預設校正點：左上->右上->右下->左下
        else:
            self.src_pts = np.float32(points)
        self.w, self.h = width, height
        self.M = self._get_matrix()

    def _get_matrix(self):
        (tl, tr, br, bl) = self.src_pts
        left, right = min(tr[0], tl[0]), max(tr[0], tl[0])
        top, bottom = min(tr[1], tl[1]), max(br[1], bl[1])
        dst_pts = np.float32([[left, top], [right, top], [right, bottom], [left, bottom]])
        return cv2.getPerspectiveTransform(self.src_pts, dst_pts)

    def transform_image(self, img):
        return cv2.warpPerspective(img, self.M, (self.w, self.h))

    def transform_points(self, pts):
        if len(pts) == 0: return pts
        pts_reshaped = pts.reshape(-1, 1, 2).astype(np.float32)
        transformed = cv2.perspectiveTransform(pts_reshaped, self.M)
        return transformed.reshape(-1, 2)