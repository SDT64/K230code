# Untitled - By: taojie - Thu Feb 19 2026

import time, os, gc, sys, math
import utime
from media.sensor import *
from media.display import *
from media.media import *
from machine import Pin, FPIOA

DETECT_WIDTH = 640
DETECT_HEIGHT = 480

# FPIOA引脚配置
fpioa = FPIOA()
fpioa.set_function(52, FPIOA.GPIO52)  # LED引脚
fpioa.set_function(21, FPIOA.GPIO21)  # KEY引脚

# 初始化LED和按键
LED = Pin(52, Pin.OUT)  # LED初始熄灭
KEY = Pin(21, Pin.IN, Pin.PULL_UP)  # 按键使用上拉电阻

# 全局变量
threshold = None  # 初始化为None表示还未学习
sensor = None
learning_roi = [(DETECT_WIDTH//2)-(100//2), (DETECT_HEIGHT//2)-(100//2), 100, 100]  # 学习区域

def wait_for_learning():
    """等待按键触发学习"""
    print("请将要追踪的颜色放在中心方框内")
    print("按下按键开始学习颜色")

    while True:
        img = sensor.snapshot()
        # 显示学习区域
        img.draw_rectangle(learning_roi, color=(255, 0, 0), thickness=2)
        Display.show_image(img)

        # 检测按键
        if KEY.value() == 0:  # 按键按下
            time.sleep_ms(10)  # 消除抖动
            if KEY.value() == 0:  # 确认按键被按下
                LED.value(1)  # 学习时点亮LED
                result = learn_color_threshold()
                LED.value(0)  # 学习完成后熄灭LED
                # 等待按键松开
                while not KEY.value():
                    pass
                return result

def learn_color_threshold():
    """颜色学习过程"""
    print("开始学习颜色阈值...")
    threshold = [50, 50, 0, 0, 0, 0]

    # 收集30帧的颜色数据
    for i in range(30):
        img = sensor.snapshot()
        # 显示进度
        img.draw_rectangle(learning_roi, color=(0, 255, 0), thickness=2)
        Display.show_image(img)

        hist = img.get_histogram(roi=learning_roi)
        lo = hist.get_percentile(0.1)
        hi = hist.get_percentile(0.9)

        threshold[0] = (threshold[0] + lo.l_value()) // 2
        threshold[1] = (threshold[1] + hi.l_value()) // 2
        threshold[2] = (threshold[2] + lo.a_value()) // 2
        threshold[3] = (threshold[3] + hi.a_value()) // 2
        threshold[4] = (threshold[4] + lo.b_value()) // 2
        threshold[5] = (threshold[5] + hi.b_value()) // 2

    print("颜色阈值学习完成:", threshold)
    return threshold

try:
    # 初始化传感器
    sensor = Sensor(width = DETECT_WIDTH, height = DETECT_HEIGHT)
    sensor.reset()
    sensor.set_framesize(width = DETECT_WIDTH, height = DETECT_HEIGHT)
    sensor.set_pixformat(Sensor.RGB565)

    # 使用虚拟显示
    Display.init(Display.VIRT, width = DETECT_WIDTH, height = DETECT_HEIGHT, fps = 100)

    # 初始化媒体管理器
    MediaManager.init()
    sensor.run()

    fps = time.clock()
    update_frames = 0

    # 等待按键触发学习
    threshold = wait_for_learning()

    while True:
        fps.tick()
        os.exitpoint()
        img = sensor.snapshot()
        img.draw_rectangle(learning_roi, color=(255, 0, 0), thickness=2)
        # 检查是否需要重新学习
        if KEY.value() == 0:  # 按键按下
            time.sleep_ms(10)  # 消除抖动
            if KEY.value() == 0:  # 确认按键被按下
                LED.value(1)  # 学习时点亮LED
                threshold = wait_for_learning()
                LED.value(0)  # 学习完成后熄灭LED
                update_frames = 0
                # 等待按键松开
                while not KEY.value():
                    pass
                continue

        # 查找色块
        if threshold:  # 只有学习完成后才查找
            blobs = img.find_blobs([threshold], pixels_threshold=200, area_threshold=200, merge=True)

            if blobs:
                largest_blob = max(blobs, key=lambda b: b.pixels())
                img.draw_rectangle(largest_blob.rect(), color=(0, 255, 0), thickness=2)
                img.draw_cross(largest_blob.cx(), largest_blob.cy(), color=(0, 255, 0))

        # 显示当前模式
        status = "按键重新学习" if threshold else "按键开始学习"
        img.draw_string(10, 10, status, color=(255, 0, 0), scale=2)
        Display.show_image(img)
        gc.collect()

except KeyboardInterrupt as e:
    print("用户停止")
except BaseException as e:
    print(f"异常: '{e}'")
finally:
    if isinstance(sensor, Sensor):
        sensor.stop()
    Display.deinit()
    os.exitpoint(os.EXITPOINT_ENABLE_SLEEP)
    time.sleep_ms(100)
    MediaManager.deinit()
    LED.value(0)  # 确保LED熄灭
