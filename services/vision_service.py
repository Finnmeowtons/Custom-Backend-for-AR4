import cv2
import numpy as np

class VisionService:
    def __init__(self):
        # Vision Settings
        self.brightness = 0
        self.contrast = 1.0
        
        # Template Matching
        self.template = None
        self.template_width = 0
        self.template_height = 0
        self.is_tracking = False
        
        # Detected Object Data
        self.last_detected_x = 0
        self.last_detected_y = 0
        self.last_score = 0.0

    def set_adjustments(self, brightness: int, contrast: float):
        self.brightness = brightness
        self.contrast = contrast

    def load_template(self, template_path: str):
        """Loads an image to search for in the camera feed."""
        try:
            self.template = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)
            self.template_width = self.template.shape[1]
            self.template_height = self.template.shape[0]
            self.is_tracking = True
            return True
        except Exception as e:
            print(f"Failed to load template: {e}")
            self.is_tracking = False
            return False

    def process_frame(self, frame):
        """
        Takes a raw BGR frame from the CameraGateway, applies brightness/contrast,
        performs template matching (if active), draws a bounding box, and returns the frame.
        """
        if frame is None:
            return None

        # 1. Apply Brightness and Contrast
        # cv2.convertScaleAbs(image, alpha=contrast, beta=brightness)
        processed_frame = cv2.convertScaleAbs(frame, alpha=self.contrast, beta=self.brightness)

        # 2. Template Matching (Find the object)
        if self.is_tracking and self.template is not None:
            # Convert frame to grayscale for matching
            gray_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2GRAY)
            
            # Perform matching
            result = cv2.matchTemplate(gray_frame, self.template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

            # If the match score is good enough (e.g., > 75% match)
            if max_val >= 0.75:
                top_left = max_loc
                bottom_right = (top_left[0] + self.template_width, top_left[1] + self.template_height)
                
                # Draw a green