import cv2
import threading


class GetImg:
    def __init__(self, source=0, width=640, height=480):

        self.cap = cv2.VideoCapture(source)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.ret, self.frame = self.cap.read()
        self.stopped = False
        self.thread = threading.Thread(target=self.update, args=())
        self.thread.daemon = True  
        self.thread.start()

    def update(self):
        while not self.stopped:
            ret, frame = self.cap.read()
            if ret:
                self.ret = ret
                self.frame = cv2.resize(frame,(640,480))
            else:
                self.stopped = True

    def get_data(self):
        return self.ret, self.frame

    def release(self):
        self.stopped = True
        if self.thread.is_alive():
            self.thread.join() 
        self.cap.release()
        cv2.destroyAllWindows()



