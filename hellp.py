import numpy as np
import matplotlib.pyplot as plt
x = np.linspace(0, 10, 100)
y = np.linspace(-20, -10, 100)
mx, my = np.meshgrid(x, y)
print(mx, my)