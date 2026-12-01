import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import time

def helloworld(str):
    print("Hello World")
    plt.imshow(mpimg.imread('Hacer.png'))
    time.sleep(5)
    plt.imshow(mpimg.imread('JD.png'))


helloworld('print')