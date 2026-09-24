import numpy as np
LEFT = np.zeros((2, 3), dtype=np.float64)
RIGHT = np.zeros((4, 5), dtype=np.float64)
RESULT = LEFT + RIGHT  # EXPECT
