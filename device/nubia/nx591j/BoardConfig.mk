#
# BoardConfig for nubia NX591J (Z17 Lite) - LineageOS 18.1 (Android 11)
# Adapted from the MoKee Q (Android 10) nx591j device tree.
#

DEVICE_PATH := device/nubia/nx591j

# Inherit from common msm8976-common
include device/nubia/msm8976-common/BoardConfigCommon.mk

# Asserts
TARGET_OTA_ASSERT_DEVICE := nx591j,NX591J

# NFC (Broadcom BCM2079x)
DEVICE_MANIFEST_FILE += $(DEVICE_PATH)/nfc/manifest.xml

# Bluetooth
BOARD_BLUETOOTH_BDROID_BUILDCFG_INCLUDE_DIR := $(DEVICE_PATH)/bluetooth

# Kernel (kernel/nubia/msm8976, nubia-development q-dev branch)
TARGET_KERNEL_SOURCE := kernel/nubia/msm8976
TARGET_KERNEL_CONFIG := lineageos_nx591j_defconfig
BOARD_KERNEL_IMAGE_NAME := Image.gz-dtb

# Partitions (stock NX591J layout)
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 4831838208
BOARD_USERDATAIMAGE_PARTITION_SIZE := 56428567552

# Power
TARGET_TAP_TO_WAKE_NODE := "/sys/class/input/input2/wake_gesture"

# Vendor security patch level
VENDOR_SECURITY_PATCH := 2017-04-01

# Inherit from the proprietary version
-include vendor/nubia/nx591j/BoardConfigVendor.mk
