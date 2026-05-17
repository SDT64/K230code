import time, os, sys
from media.sensor import *
from media.display import *
from media.media import *
from machine import FPIOA, Pin, PWM

sensor = None

try:
    print("程序启动...")

    # 1. 优先初始化显示器
    # 尝试关闭 to_ide=True 看看是否能腾出 buffer，或者调低 IDE 预览质量
    Display.init(Display.ST7701, to_ide=True)

    # 2. 硬件引脚
    fpioa = FPIOA()
    fpioa.set_function(33, FPIOA.GPIO33)
    fpioa.set_function(46, FPIOA.PWM2)
    laser_pin = Pin(33, Pin.OUT)

    # 3. PWM (遵循新版本标准，不使用 enable)
    pwm = PWM(2, freq=50, duty=0)

    # 4. 传感器初始化 - ！！关键修改点！！
    # 你的 GC2093 硬件输出是 1280x960，建议这里先匹配硬件或调低
    sensor = Sensor(width=1280, height=960)
    sensor.reset()
    # 降低输出分辨率到 640x480 可以极大减轻 VB 内存压力
    sensor.set_framesize(width=640, height=480)
    sensor.set_pixformat(Sensor.RGB565)

    # 5. 媒体管理器初始化
    MediaManager.init()

    sensor.run()
    clock = time.clock()
    counter = 0

    while True:
        os.exitpoint()
        clock.tick()

        # 舵机逻辑 (确保 duty 为 int)
        duty_percent = (0.5 + 2.0 * counter / 50.0) / 20.0 * 100.0
        pwm.duty(int(duty_percent))

        if counter == 0:
            laser_pin.value(not laser_pin.value())

        counter = (counter + 1) % 50

        # 获取图像
        img = sensor.snapshot(chn=CAM_CHN_ID_0)

        # 如果不做复杂的 AI 识别，可以跳过 midpoint_pool 来节省 buffer 消耗
        # img.midpoint_pool(2, 2)

        # 居中显示 (640x480 图片在 800x480 屏幕上，x 偏移为 (800-640)//2 = 80)
        Display.show_image(img, x=80, y=0)

except KeyboardInterrupt:
    print("用户停止")
except BaseException as e:
    print(f"致命错误: {e}")
finally:
    if sensor:
        sensor.stop()
    MediaManager.deinit()
    Display.deinit()
    time.sleep_ms(100)
    os.exitpoint(os.EXITPOINT_ENABLE_SLEEP)
